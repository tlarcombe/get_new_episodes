"""
Library scanner - discovers local TV shows and episodes.
"""

import logging
import re
from pathlib import Path
from typing import Dict, List, Set, Optional
from dataclasses import dataclass


@dataclass
class LocalEpisode:
    """Represents a local episode file."""
    show_name: str
    season: int
    episode: int
    file_path: Path

    def __str__(self) -> str:
        return f"{self.show_name} S{self.season:02d}E{self.episode:02d} - {self.file_path.name}"


@dataclass
class LocalShow:
    """Represents a local TV show with its episodes."""
    name: str
    path: Path
    episodes: List[LocalEpisode]
    seasons: Set[int]

    def get_episodes_for_season(self, season: int) -> List[LocalEpisode]:
        """Get all episodes for a specific season."""
        return [ep for ep in self.episodes if ep.season == season]

    def has_episode(self, season: int, episode: int) -> bool:
        """Check if we have a specific episode."""
        return any(ep.season == season and ep.episode == episode for ep in self.episodes)

    def __str__(self) -> str:
        return f"{self.name} ({len(self.episodes)} episodes across {len(self.seasons)} seasons)"


class LibraryScanner:
    """Scans local TV library to discover shows and episodes."""

    # Common video file extensions
    VIDEO_EXTENSIONS = {'.mkv', '.mp4', '.avi', '.m4v', '.ts', '.mov'}

    # Episode filename patterns (S01E01, 1x01, etc.)
    EPISODE_PATTERNS = [
        re.compile(r'[Ss](\d{1,2})[Ee](\d{1,3})', re.IGNORECASE),  # S01E01, s1e1
        re.compile(r'(\d{1,2})x(\d{1,3})', re.IGNORECASE),          # 1x01
        re.compile(r'Season[.\s]*(\d{1,2})[.\s]*Episode[.\s]*(\d{1,3})', re.IGNORECASE),  # Season 1 Episode 1
    ]

    def __init__(self, library_path: Path):
        self.library_path = Path(library_path)
        self.logger = logging.getLogger(__name__)

        if not self.library_path.exists():
            raise ValueError(f"Library path does not exist: {library_path}")

        if not self.library_path.is_dir():
            raise ValueError(f"Library path is not a directory: {library_path}")

    def scan(self) -> List[LocalShow]:
        """
        Scan the library and return all discovered shows.

        Expected structure:
          /mnt/raid0/media/tv/Show Name/Season 01/episode.mkv
          or
          /mnt/raid0/media/tv/Show Name/episode.mkv
        """
        self.logger.info(f"Scanning library: {self.library_path}")
        shows_dict: Dict[str, List[LocalEpisode]] = {}
        show_paths: Dict[str, Path] = {}

        # Iterate through show directories
        for show_dir in self.library_path.iterdir():
            if not show_dir.is_dir():
                continue

            show_name = show_dir.name
            self.logger.debug(f"Scanning show: {show_name}")

            # Find all video files recursively in this show directory
            episodes = self._scan_show_directory(show_dir, show_name)

            if episodes:
                shows_dict[show_name] = episodes
                show_paths[show_name] = show_dir
                self.logger.info(f"Found {len(episodes)} episodes for {show_name}")

        # Convert to LocalShow objects
        shows = []
        for show_name, episodes in shows_dict.items():
            seasons = set(ep.season for ep in episodes)
            show = LocalShow(
                name=show_name,
                path=show_paths[show_name],
                episodes=sorted(episodes, key=lambda e: (e.season, e.episode)),
                seasons=seasons
            )
            shows.append(show)

        self.logger.info(f"Scan complete: found {len(shows)} shows")
        return shows

    def _scan_show_directory(self, show_dir: Path, show_name: str) -> List[LocalEpisode]:
        """Scan a show directory for episode files."""
        episodes = []

        # Find all video files recursively
        for video_file in show_dir.rglob('*'):
            if not video_file.is_file():
                continue

            if video_file.suffix.lower() not in self.VIDEO_EXTENSIONS:
                continue

            # Try to extract season and episode from filename
            episode_info = self._parse_episode_info(video_file.name)

            if episode_info:
                season, episode = episode_info
                local_ep = LocalEpisode(
                    show_name=show_name,
                    season=season,
                    episode=episode,
                    file_path=video_file
                )
                episodes.append(local_ep)
                self.logger.debug(f"  Found: S{season:02d}E{episode:02d} - {video_file.name}")
            else:
                self.logger.debug(f"  Could not parse episode info from: {video_file.name}")

        return episodes

    def _parse_episode_info(self, filename: str) -> Optional[tuple]:
        """
        Extract season and episode number from filename.

        Returns: (season, episode) tuple or None if not found
        """
        for pattern in self.EPISODE_PATTERNS:
            match = pattern.search(filename)
            if match:
                season = int(match.group(1))
                episode = int(match.group(2))
                return (season, episode)

        return None
