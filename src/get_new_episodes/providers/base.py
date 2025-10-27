"""
Base provider class for all episode sources.
"""

from abc import ABC, abstractmethod
from typing import List
import logging

from get_new_episodes.models import Episode


class BaseProvider(ABC):
    """Abstract base class for episode providers."""

    def __init__(self, config: dict):
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    def get_episodes(self) -> List[Episode]:
        """
        Fetch episodes from this provider.

        Returns:
            List of Episode objects
        """
        pass

    def _get_source_name(self, name: str) -> str:
        """Generate a source identifier."""
        return f"{self.__class__.__name__.replace('Provider', '')}:{name}"
