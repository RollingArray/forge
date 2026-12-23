"""
File: auth_session_model.py
Title: Authentication Session Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the API response returned after successful FORGE authentication.

Responsibilities:
-----------------
- Represent the issued access token and token type.
- Include the authenticated user's profile.
- Provide the established camelCase response aliases.
"""

from pydantic import BaseModel, ConfigDict

from app.models.auth_user_model import AuthUserModel


class AuthSessionModel(BaseModel):
    """HTTP response model for a successful FORGE authentication."""

    model_config = ConfigDict(
        populate_by_name=True,
        alias_generator=lambda field_name: {
            "access_token": "accessToken",
            "token_type": "tokenType",
        }.get(field_name, field_name),
    )

    access_token: str
    token_type: str
    user: AuthUserModel
