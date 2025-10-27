#!/usr/bin/env python3
"""
Main entry point for get_new_episodes.
Scans local TV library and identifies missing episodes.
"""

import argparse
import logging
import sys
from pathlib import Path

import yaml

from get_new_episodes.library_scanner import LibraryScanner
from get_new_episodes.providers.tvmaze import TVMazeProvider
from get_new_episodes.comparator import Comparator


def setup_logging(verbose: bool = False) -> None:
    """Configure logging for the application."""
    log_level = logging.DEBUG if verbose else logging.INFO
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Ensure logs directory exists
    Path("logs").mkdir(exist_ok=True)

    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("logs/get_episodes.log")
        ]
    )


def load_config(config_path: Path) -> dict:
    """Load configuration from YAML file."""
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description="Scan TV library and identify missing episodes"
    )
    parser.add_argument(
        "-c", "--config",
        type=Path,
        default=Path("config.yml"),
        help="Path to configuration file (default: config.yml)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    parser.add_argument(
        "-l", "--library-path",
        type=Path,
        help="Override library path from config"
    )
    parser.add_argument(
        "--show",
        type=str,
        help="Only check specific show (by name)"
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Show summary only (don't list individual missing episodes)"
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    try:
        # Load configuration
        logger.info(f"Loading configuration from {args.config}")
        config = load_config(args.config)

        # Get library path
        library_path = args.library_path or config.get("library", {}).get("path")
        if not library_path:
            raise ValueError("Library path not specified in config or command line")

        library_path = Path(library_path)

        # Scan library
        logger.info(f"Scanning library: {library_path}")
        scanner = LibraryScanner(library_path)
        local_shows = scanner.scan()

        if not local_shows:
            logger.warning("No shows found in library")
            return 0

        # Filter to specific show if requested
        if args.show:
            local_shows = [s for s in local_shows if args.show.lower() in s.name.lower()]
            if not local_shows:
                logger.error(f"Show '{args.show}' not found in library")
                return 1

        logger.info(f"Found {len(local_shows)} show(s) in library")

        # Initialize TVMaze provider
        tvmaze_config = config.get("tvmaze", {})
        tvmaze = TVMazeProvider(tvmaze_config)

        # Get TVMaze ID mapping from config if available
        tvmaze_mapping = config.get("library", {}).get("tvmaze_mapping", {})

        # Compare shows
        logger.info("Comparing against TVMaze database...")
        comparator = Comparator(tvmaze)
        comparisons = comparator.compare_all_shows(local_shows, tvmaze_mapping)

        # Display results
        print("\n" + "=" * 80)
        print("MISSING EPISODES REPORT")
        print("=" * 80)

        total_missing = 0
        shows_with_missing = 0

        for comparison in comparisons:
            if comparison.tvmaze_id is None:
                print(f"\n{comparison.show_name}")
                print("  ⚠ Could not find on TVMaze - skipping")
                continue

            if args.summary:
                # Summary mode - just show counts
                if comparison.has_missing_episodes:
                    shows_with_missing += 1
                    total_missing += len(comparison.missing_episodes)
                    print(f"\n{comparison.show_name}: {len(comparison.missing_episodes)} missing episodes")
            else:
                # Detailed mode - show all missing episodes
                print(comparison)
                if comparison.has_missing_episodes:
                    shows_with_missing += 1
                    total_missing += len(comparison.missing_episodes)

        # Summary
        print("\n" + "=" * 80)
        print(f"SUMMARY: {shows_with_missing} show(s) with missing episodes ({total_missing} total)")
        print("=" * 80)

        return 0

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=args.verbose)
        return 1


if __name__ == "__main__":
    sys.exit(main())
