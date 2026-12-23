"""
File: auth_session.py
Title: Authentication Session Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the authenticated session returned after successful FORGE login.

Responsibilities:
-----------------
- Represent the issued access token.
- Capture the token type.
- Associate the authenticated user identity with the session.
"""

from dataclasses import dataclass

from app.interfaces.auth_user import AuthUser


@dataclass(frozen=True)
class AuthSession:
    """Authenticated FORGE session returned after successful login."""

    access_token: str
    token_type: str
    user: AuthUser
