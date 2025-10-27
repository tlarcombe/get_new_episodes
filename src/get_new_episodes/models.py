"""
Data models for episodes.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Episode:
    """Represents a single episode from any source."""

    title: str
    source: str  # e.g., "RSS:TechPodcast", "TVMaze:Breaking Bad", "YouTube:ChannelName"
    url: Optional[str] = None
    published_date: Optional[datetime] = None
    description: Optional[str] = None
    season: Optional[int] = None
    episode_number: Optional[int] = None
    duration: Optional[int] = None  # Duration in seconds

    @property
    def unique_id(self) -> str:
        """Generate a unique identifier for this episode."""
        base = f"{self.source}:{self.title}"
        if self.season and self.episode_number:
            base += f":S{self.season:02d}E{self.episode_number:02d}"
        if self.published_date:
            base += f":{self.published_date.isoformat()}"
        return base

    def __str__(self) -> str:
        """Human-readable string representation."""
        parts = [f"[{self.source}] {self.title}"]

        if self.season and self.episode_number:
            parts.append(f"(S{self.season:02d}E{self.episode_number:02d})")

        if self.published_date:
            parts.append(f"- {self.published_date.strftime('%Y-%m-%d')}")

        if self.url:
            parts.append(f"\n  URL: {self.url}")

        if self.description:
            desc = self.description[:100] + "..." if len(self.description) > 100 else self.description
            parts.append(f"\n  {desc}")

        return " ".join(parts)
