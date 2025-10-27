"""
TVMaze API provider for TV show episodes.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
import requests
import time

from get_new_episodes.models import Episode
from get_new_episodes.providers.base import BaseProvider


class TVMazeProvider(BaseProvider):
    """Provider for TV show episodes via TVMaze API."""

    BASE_URL = "https://api.tvmaze.com"

    def __init__(self, config: dict):
        super().__init__(config)
        self.rate_limit_delay = 0.5  # Be nice to the API - 500ms between requests

    def search_show(self, show_name: str) -> Optional[Dict[str, Any]]:
        """
        Search for a show by name.

        Returns: Show info dict with 'id' and 'name' or None if not found
        """
        try:
            self.logger.debug(f"Searching TVMaze for: {show_name}")
            url = f"{self.BASE_URL}/search/shows"
            params = {"q": show_name}

            time.sleep(self.rate_limit_delay)
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()

            results = response.json()

            if results:
                # Return the first (best) match
                show_data = results[0]["show"]
                return {
                    "id": show_data["id"],
                    "name": show_data["name"],
                    "premiered": show_data.get("premiered"),
                    "status": show_data.get("status"),
                    "url": show_data.get("url")
                }

            return None

        except Exception as e:
            self.logger.error(f"Error searching for show '{show_name}': {e}")
            return None

    def get_episodes(self) -> List[Episode]:
        """Fetch episodes from all configured TV shows."""
        all_episodes = []

        for show_config in self.config.get("shows", []):
            show_id = show_config.get("id")
            show_name = show_config.get("name")

            if not show_id:
                self.logger.warning(f"TV show missing ID: {show_config}")
                continue

            try:
                self.logger.debug(f"Fetching episodes for: {show_name}")
                episodes = self._fetch_show_episodes(show_id, show_name)
                all_episodes.extend(episodes)
            except Exception as e:
                self.logger.error(f"Error fetching episodes for {show_name}: {e}")

        return all_episodes

    def get_aired_episodes(self, show_id: int, show_name: str) -> List[Episode]:
        """
        Fetch only episodes that have already aired.

        Returns: List of Episode objects for aired episodes only
        """
        all_episodes = self._fetch_show_episodes(show_id, show_name)

        # Filter to only aired episodes (published_date is in the past)
        now = datetime.now()
        aired_episodes = [ep for ep in all_episodes if ep.published_date and ep.published_date <= now]

        return aired_episodes

    def _fetch_show_episodes(self, show_id: int, show_name: str) -> List[Episode]:
        """Fetch all episodes for a specific show."""
        url = f"{self.BASE_URL}/shows/{show_id}/episodes"

        time.sleep(self.rate_limit_delay)
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        episodes_data = response.json()
        episodes = []

        for ep_data in episodes_data:
            # Parse air date
            air_date = None
            if ep_data.get("airdate"):
                try:
                    air_date = datetime.strptime(ep_data["airdate"], "%Y-%m-%d")
                except ValueError:
                    pass

            # Get episode URL
            url = ep_data.get("url")

            # Get summary (strip HTML tags if present)
            summary = ep_data.get("summary", "")
            if summary:
                import re
                summary = re.sub(r'<[^>]+>', '', summary)

            episode = Episode(
                title=ep_data.get("name", "Unknown"),
                source=self._get_source_name(show_name),
                url=url,
                published_date=air_date,
                description=summary,
                season=ep_data.get("season"),
                episode_number=ep_data.get("number"),
                duration=(ep_data.get("runtime") or 0) * 60  # Convert minutes to seconds
            )
            episodes.append(episode)

        return episodes
