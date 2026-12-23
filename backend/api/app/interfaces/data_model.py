"""
File: data_model.py
Title: Data Model Domain Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the domain representation of a FORGE synthetic data model.

Responsibilities:
-----------------
- Represent data model identity and ownership.
- Capture descriptive metadata, color and tags.
- Track the data model lifecycle status.
- Preserve creation and modification timestamps.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DataModel:
    """Represent a FORGE synthetic data model."""

    data_model_id: str
    owner_user_id: str
    name: str
    description: str
    color: str
    tags: list[str]
    status: str
    created_at: datetime
    updated_at: datetime
