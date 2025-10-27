"""
YouTube provider for tracking new videos from channels.
"""

from datetime import datetime
from typing import List
import feedparser

from get_new_episodes.models import Episode
from get_new_episodes.providers.base import BaseProvider


class YouTubeProvider(BaseProvider):
    """Provider for YouTube channels via RSS feeds."""

    def get_episodes(self) -> List[Episode]:
        """Fetch new videos from all configured YouTube channels."""
        all_episodes = []

        for channel_config in self.config.get("channels", []):
            channel_id = channel_config.get("id")
            channel_name = channel_config.get("name", channel_id)

            if not channel_id:
                self.logger.warning(f"YouTube channel missing ID: {channel_config}")
                continue

            try:
                self.logger.debug(f"Fetching videos for: {channel_name}")
                episodes = self._fetch_channel_videos(channel_id, channel_name)
                all_episodes.extend(episodes)
            except Exception as e:
                self.logger.error(f"Error fetching videos for {channel_name}: {e}")

        return all_episodes

    def _fetch_channel_videos(self, channel_id: str, channel_name: str) -> List[Episode]:
        """Fetch videos from a YouTube channel using RSS feed."""
        # YouTube provides RSS feeds for channels
        rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"

        feed = feedparser.parse(rss_url)
        episodes = []

        for entry in feed.entries:
            # Parse publication date
            pub_date = None
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                pub_date = datetime(*entry.published_parsed[:6])

            # Get video description
            description = entry.summary if hasattr(entry, 'summary') else None

            # Get video URL
            url = entry.link if hasattr(entry, 'link') else None

            episode = Episode(
                title=entry.title,
                source=self._get_source_name(channel_name),
                url=url,
                published_date=pub_date,
                description=description
            )
            episodes.append(episode)

        return episodes
