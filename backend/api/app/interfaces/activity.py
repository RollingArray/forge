"""
File: activity.py
Title: Activity Domain Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the immutable domain representation of a FORGE activity event.

Responsibilities:
-----------------
- Represent persisted activity event identity and ownership.
- Capture the activity actor, type, title and description.
- Associate activities with data models and generation jobs.
- Preserve event timestamps and optional metadata.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class Activity:
    """Represent a persisted FORGE activity event."""

    activity_id: str
    owner_user_id: str
    actor_user_id: str
    type: str
    title: str
    description: str
    timestamp: datetime
    data_model_id: str | None = None
    job_id: str | None = None
    metadata: dict[str, Any] | None = None
