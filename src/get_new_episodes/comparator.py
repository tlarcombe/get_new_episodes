"""
Comparator - compares local library against online sources to find missing episodes.
"""

import logging
from dataclasses import dataclass
from typing import List, Dict, Set, Optional
from datetime import datetime

from get_new_episodes.library_scanner import LocalShow, LocalEpisode
from get_new_episodes.models import Episode
from get_new_episodes.providers.tvmaze import TVMazeProvider


@dataclass
class MissingEpisode:
    """Represents an episode that's aired but not in local library."""
    show_name: str
    season: int
    episode: int
    title: str
    air_date: Optional[datetime]
    url: Optional[str]

    def __str__(self) -> str:
        date_str = f" (aired {self.air_date.strftime('%Y-%m-%d')})" if self.air_date else ""
        url_str = f"\n    URL: {self.url}" if self.url else ""
        return f"  S{self.season:02d}E{self.episode:02d} - {self.title}{date_str}{url_str}"


@dataclass
class ShowComparison:
    """Results of comparing a show's local vs remote episodes."""
    show_name: str
    local_show: Optional[LocalShow]
    tvmaze_id: Optional[int]
    tvmaze_name: Optional[str]
    local_episode_count: int
    aired_episode_count: int
    missing_episodes: List[MissingEpisode]

    @property
    def has_missing_episodes(self) -> bool:
        return len(self.missing_episodes) > 0

    def __str__(self) -> str:
        lines = [f"\n{self.show_name}"]

        if self.tvmaze_name and self.tvmaze_name != self.show_name:
            lines.append(f"  (matched to: {self.tvmaze_name})")

        lines.append(f"  Local: {self.local_episode_count} episodes")
        lines.append(f"  Aired: {self.aired_episode_count} episodes")

        if self.has_missing_episodes:
            lines.append(f"  Missing: {len(self.missing_episodes)} episodes")
            lines.append("")
            for missing in sorted(self.missing_episodes, key=lambda e: (e.season, e.episode)):
                lines.append(str(missing))
        else:
            lines.append("  ✓ All aired episodes present!")

        return "\n".join(lines)


class Comparator:
    """Compares local library against online sources."""

    def __init__(self, tvmaze_provider: TVMazeProvider):
        self.tvmaze = tvmaze_provider
        self.logger = logging.getLogger(__name__)

    def compare_show(self, local_show: LocalShow, tvmaze_id: Optional[int] = None) -> ShowComparison:
        """
        Compare a local show against TVMaze data.

        Args:
            local_show: The local show to check
            tvmaze_id: Optional TVMaze ID. If not provided, will search by name.

        Returns:
            ShowComparison object with results
        """
        self.logger.info(f"Comparing show: {local_show.name}")

        # Get TVMaze show info
        if tvmaze_id is None:
            self.logger.debug(f"Searching TVMaze for: {local_show.name}")
            show_info = self.tvmaze.search_show(local_show.name)

            if not show_info:
                self.logger.warning(f"Could not find '{local_show.name}' on TVMaze")
                return ShowComparison(
                    show_name=local_show.name,
                    local_show=local_show,
                    tvmaze_id=None,
                    tvmaze_name=None,
                    local_episode_count=len(local_show.episodes),
                    aired_episode_count=0,
                    missing_episodes=[]
                )

            tvmaze_id = show_info["id"]
            tvmaze_name = show_info["name"]
        else:
            tvmaze_name = None

        # Get aired episodes from TVMaze
        self.logger.debug(f"Fetching aired episodes from TVMaze (ID: {tvmaze_id})")
        aired_episodes = self.tvmaze.get_aired_episodes(tvmaze_id, tvmaze_name or local_show.name)

        # Find missing episodes
        missing = self._find_missing_episodes(local_show, aired_episodes)

        return ShowComparison(
            show_name=local_show.name,
            local_show=local_show,
            tvmaze_id=tvmaze_id,
            tvmaze_name=tvmaze_name,
            local_episode_count=len(local_show.episodes),
            aired_episode_count=len(aired_episodes),
            missing_episodes=missing
        )

    def compare_all_shows(self, local_shows: List[LocalShow],
                          tvmaze_mapping: Optional[Dict[str, int]] = None) -> List[ShowComparison]:
        """
        Compare all local shows against TVMaze.

        Args:
            local_shows: List of local shows to check
            tvmaze_mapping: Optional dict mapping local show names to TVMaze IDs

        Returns:
            List of ShowComparison objects
        """
        comparisons = []
        tvmaze_mapping = tvmaze_mapping or {}

        for local_show in local_shows:
            tvmaze_id = tvmaze_mapping.get(local_show.name)
            comparison = self.compare_show(local_show, tvmaze_id)
            comparisons.append(comparison)

        return comparisons

    def _find_missing_episodes(self, local_show: LocalShow,
                               aired_episodes: List[Episode]) -> List[MissingEpisode]:
        """Find episodes that have aired but aren't in the local library."""
        missing = []

        for aired_ep in aired_episodes:
            # Skip if episode info is incomplete
            if aired_ep.season is None or aired_ep.episode_number is None:
                continue

            # Check if we have this episode locally
            if not local_show.has_episode(aired_ep.season, aired_ep.episode_number):
                missing.append(MissingEpisode(
                    show_name=local_show.name,
                    season=aired_ep.season,
                    episode=aired_ep.episode_number,
                    title=aired_ep.title,
                    air_date=aired_ep.published_date,
                    url=aired_ep.url
                ))

        return missing
