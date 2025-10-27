"""
Episode manager - coordinates checking sources and tracking state.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from get_new_episodes.models import Episode
from get_new_episodes.providers.base import BaseProvider
from get_new_episodes.providers.rss import RSSProvider
from get_new_episodes.providers.tvmaze import TVMazeProvider
from get_new_episodes.providers.youtube import YouTubeProvider


class EpisodeManager:
    """Manages episode tracking across multiple providers."""

    def __init__(self, config: dict, dry_run: bool = False, data_dir: Path = Path("data")):
        self.config = config
        self.dry_run = dry_run
        self.data_dir = data_dir
        self.logger = logging.getLogger(__name__)

        # Ensure data directory exists
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # State file to track seen episodes
        self.state_file = self.data_dir / "seen_episodes.json"
        self.seen_episodes = self._load_state()

        # Initialize providers
        self.providers: Dict[str, BaseProvider] = {}
        self._init_providers()

    def _init_providers(self) -> None:
        """Initialize configured providers."""
        if "rss" in self.config.get("providers", {}):
            self.providers["rss"] = RSSProvider(self.config["providers"]["rss"])

        if "tvmaze" in self.config.get("providers", {}):
            self.providers["tvmaze"] = TVMazeProvider(self.config["providers"]["tvmaze"])

        if "youtube" in self.config.get("providers", {}):
            self.providers["youtube"] = YouTubeProvider(self.config["providers"]["youtube"])

    def _load_state(self) -> Dict[str, Any]:
        """Load previously seen episodes from state file."""
        if not self.state_file.exists():
            return {"episodes": {}}

        try:
            with open(self.state_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Error loading state file: {e}")
            return {"episodes": {}}

    def _save_state(self) -> None:
        """Save seen episodes to state file."""
        if self.dry_run:
            self.logger.info("Dry run: skipping state save")
            return

        try:
            with open(self.state_file, 'w') as f:
                json.dump(self.seen_episodes, f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving state file: {e}")

    def _is_new_episode(self, episode: Episode) -> bool:
        """Check if episode has been seen before."""
        episode_id = episode.unique_id
        return episode_id not in self.seen_episodes["episodes"]

    def _mark_seen(self, episode: Episode) -> None:
        """Mark episode as seen."""
        episode_id = episode.unique_id
        self.seen_episodes["episodes"][episode_id] = {
            "title": episode.title,
            "source": episode.source,
            "first_seen": datetime.now().isoformat()
        }

    def check_all_sources(self, provider_filter: Optional[str] = None) -> List[Episode]:
        """Check all configured sources for new episodes."""
        all_new_episodes = []

        providers_to_check = self.providers
        if provider_filter:
            if provider_filter not in self.providers:
                self.logger.warning(f"Provider '{provider_filter}' not configured")
                return []
            providers_to_check = {provider_filter: self.providers[provider_filter]}

        for provider_name, provider in providers_to_check.items():
            self.logger.info(f"Checking provider: {provider_name}")

            try:
                episodes = provider.get_episodes()

                # Filter to only new episodes
                new_episodes = [ep for ep in episodes if self._is_new_episode(ep)]

                if new_episodes:
                    self.logger.info(f"Found {len(new_episodes)} new episode(s) from {provider_name}")
                    all_new_episodes.extend(new_episodes)

                    # Mark as seen
                    for episode in new_episodes:
                        self._mark_seen(episode)
                else:
                    self.logger.info(f"No new episodes from {provider_name}")

            except Exception as e:
                self.logger.error(f"Error checking provider {provider_name}: {e}")

        # Save updated state
        if all_new_episodes:
            self._save_state()

        return all_new_episodes
