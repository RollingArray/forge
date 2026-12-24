"""
File: activity_repository.py
Title: Activity Repository Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define persistence operations for FORGE activity events.

Responsibilities:
-----------------
- Specify activity event creation.
- Define retrieval of recent activities by workspace owner.
- Define retrieval of activities associated with a data model.
- Provide a persistence abstraction for activity services.
"""

from abc import ABC, abstractmethod

from app.constants.activity import ActivityType
from app.interfaces.activity import Activity


class ActivityRepository(ABC):
    """Define persistence operations for FORGE activity events."""

    @abstractmethod
    def create(
        self,
        owner_user_id: str,
        actor_user_id: str,
        activity_type: ActivityType,
        title: str,
        description: str,
        data_model_id: str | None = None,
        job_id: str | None = None,
        metadata: dict | None = None,
    ) -> Activity:
        """Create and persist an activity event."""
        raise NotImplementedError

    @abstractmethod
    def get_recent_by_owner_user_id(
        self,
        owner_user_id: str,
        limit: int = 10,
    ) -> list[Activity]:
        """Return recent activity events for a workspace owner."""
        raise NotImplementedError

    @abstractmethod
    def get_by_data_model_id(
        self,
        data_model_id: str,
        limit: int = 50,
    ) -> list[Activity]:
        """Return recent activity events for a data model."""
        raise NotImplementedError
