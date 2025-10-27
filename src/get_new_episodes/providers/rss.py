"""
RSS feed provider for podcasts and other RSS-based content.
"""

from datetime import datetime
from typing import List
import feedparser

from get_new_episodes.models import Episode
from get_new_episodes.providers.base import BaseProvider


class RSSProvider(BaseProvider):
    """Provider for RSS feeds (podcasts, blogs, etc.)."""

    def get_episodes(self) -> List[Episode]:
        """Fetch episodes from all configured RSS feeds."""
        all_episodes = []

        for feed_config in self.config.get("feeds", []):
            feed_url = feed_config.get("url")
            feed_name = feed_config.get("name", feed_url)

            if not feed_url:
                self.logger.warning(f"RSS feed missing URL: {feed_config}")
                continue

            try:
                self.logger.debug(f"Fetching RSS feed: {feed_name}")
                episodes = self._fetch_feed(feed_url, feed_name)
                all_episodes.extend(episodes)
            except Exception as e:
                self.logger.error(f"Error fetching RSS feed {feed_name}: {e}")

        return all_episodes

    def _fetch_feed(self, url: str, name: str) -> List[Episode]:
        """Fetch and parse a single RSS feed."""
        feed = feedparser.parse(url)
        episodes = []

        for entry in feed.entries:
            # Parse publication date
            pub_date = None
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                pub_date = datetime(*entry.published_parsed[:6])

            # Get episode description
            description = None
            if hasattr(entry, 'summary'):
                description = entry.summary
            elif hasattr(entry, 'description'):
                description = entry.description

            # Get episode URL
            url = entry.link if hasattr(entry, 'link') else None

            episode = Episode(
                title=entry.title,
                source=self._get_source_name(name),
                url=url,
                published_date=pub_date,
                description=description
            )
            episodes.append(episode)

        return episodes
