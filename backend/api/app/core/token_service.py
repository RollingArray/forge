"""
File: token_service.py
Title: Access Token Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Create and validate signed development access tokens for FORGE users.

Responsibilities:
-----------------
- Load development token configuration.
- Validate the configured JWT signing secret.
- Create signed access tokens with user identity claims and expiry.
- Validate access tokens and resolve authenticated user details.
"""

from datetime import datetime, timedelta, timezone
import os

import jwt
from jwt import InvalidTokenError

from app.core.authentication_settings import load_authentication_configuration
from app.interfaces.auth_user import AuthUser


class TokenService:
    """Service responsible for development access token operations."""

    def __init__(self) -> None:
        configuration = load_authentication_configuration()
        self._configuration = configuration.development_token

        secret = os.environ.get("FORGE_JWT_SECRET", "")
        if len(secret.encode("utf-8")) < 32:
            raise RuntimeError(
                "FORGE_JWT_SECRET must be configured with at least "
                "32 bytes before starting FORGE."
            )

        self._secret = secret

    def create_access_token(self, user: AuthUser) -> str:
        """Create a signed development JWT for an authenticated user."""
        issued_at = datetime.now(timezone.utc)
        expires_at = issued_at + timedelta(
            minutes=self._configuration.expiration_minutes
        )

        payload = {
            "sub": user.user_id,
            "email": user.email,
            "display_name": user.display_name,
            "iat": issued_at,
            "exp": expires_at,
        }

        return jwt.encode(
            payload,
            self._secret,
            algorithm=self._configuration.algorithm,
        )

    def validate_access_token(self, access_token: str) -> AuthUser:
        """Validate a development JWT and return its authenticated user."""
        try:
            payload = jwt.decode(
                access_token,
                self._secret,
                algorithms=[self._configuration.algorithm],
            )
        except InvalidTokenError as error:
            raise ValueError(
                "Invalid or expired access token."
            ) from error

        user_id = payload.get("sub")
        email = payload.get("email")
        display_name = payload.get("display_name")

        if not all(
            isinstance(value, str)
            for value in (user_id, email, display_name)
        ):
            raise ValueError(
                "Access token does not contain a valid user."
            )

        return AuthUser(
            user_id=user_id,
            email=email,
            display_name=display_name,
        )
