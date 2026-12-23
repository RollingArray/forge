"""
File: data_model_access.py
Title: Data Model Access Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the domain representation of user access to a shared data model.

Responsibilities:
-----------------
- Associate a user with a shared data model.
- Represent the granted collaboration role.
- Preserve the access grant timestamp.
"""

from dataclasses import dataclass
from datetime import datetime

from app.constants.data_model_access import DataModelAccessRole


@dataclass(frozen=True)
class DataModelAccess:
    """Represent a user's access to a shared FORGE data model."""

    data_model_id: str
    user_id: str
    role: DataModelAccessRole
    granted_at: datetime
