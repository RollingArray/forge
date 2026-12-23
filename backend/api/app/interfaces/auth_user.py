"""
File: auth_user.py
Title: Authenticated User Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the stable identity representation of an authenticated FORGE user.

Responsibilities:
-----------------
- Represent stable user identity and email address.
- Capture the user's display name.
- Support optional employee identification.
- Preserve optional corporate profile attributes.
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AuthUser:
    """Stable FORGE identity with optional corporate profile data."""

    user_id: str
    email: str
    display_name: str
    employee_id: str | None = None
    profile: dict[str, Any] | None = None
