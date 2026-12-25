"""
File: data_model_access.py
Title: Data Model Access Roles

Author:
-------
Ranjoy Sen

Purpose:
--------
Define access roles available for shared FORGE data models.

Responsibilities:
-----------------
- Define supported data model access roles.
- Distinguish contributor and viewer capabilities.
- Provide canonical role values for collaboration services.
"""

from enum import StrEnum
from typing import Literal


class DataModelAccessRole(StrEnum):
    """Roles granted to users other than the data model owner."""

    CONTRIBUTOR = "CONTRIBUTOR"
    VIEWER = "VIEWER"


DataModelEffectiveAccessRole = (
    DataModelAccessRole | Literal["OWNER"]
)
