"""
Tests for Episode model.
"""

from datetime import datetime
from get_new_episodes.models import Episode


def test_episode_creation():
    """Test basic episode creation."""
    episode = Episode(
        title="Test Episode",
        source="RSS:TestPodcast",
        url="https://example.com/episode1",
        published_date=datetime(2024, 1, 15, 10, 0, 0)
    )

    assert episode.title == "Test Episode"
    assert episode.source == "RSS:TestPodcast"
    assert episode.url == "https://example.com/episode1"


def test_episode_unique_id():
    """Test unique ID generation."""
    episode1 = Episode(
        title="Episode 1",
        source="RSS:Podcast",
        published_date=datetime(2024, 1, 15)
    )

    episode2 = Episode(
        title="Episode 1",
        source="RSS:Podcast",
        published_date=datetime(2024, 1, 15)
    )

    # Same episodes should have same unique_id
    assert episode1.unique_id == episode2.unique_id


def test_episode_unique_id_with_season_episode():
    """Test unique ID includes season/episode numbers."""
    episode = Episode(
        title="Pilot",
        source="TVMaze:Breaking Bad",
        season=1,
        episode_number=1
    )

    assert "S01E01" in episode.unique_id


def test_episode_str_representation():
    """Test string representation of episode."""
    episode = Episode(
        title="Test Episode",
        source="RSS:Podcast",
        url="https://example.com/ep1",
        published_date=datetime(2024, 1, 15),
        description="A test episode description"
    )

    str_repr = str(episode)
    assert "Test Episode" in str_repr
    assert "[RSS:Podcast]" in str_repr
    assert "2024-01-15" in str_repr
