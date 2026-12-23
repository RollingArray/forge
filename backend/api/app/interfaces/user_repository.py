"""
File: user_repository.py
Title: User Repository Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define persistence operations for FORGE user identities.

Responsibilities:
-----------------
- Specify user lookup by email address and stable identifier.
- Define creation of persistent user records.
- Support user searches by email or display name.
- Provide a persistence abstraction for identity services.
"""

from abc import ABC, abstractmethod

from app.interfaces.auth_user import AuthUser


class UserRepository(ABC):
    """Contract for persistent FORGE user management."""

    @abstractmethod
    def get_by_email(self, email: str) -> AuthUser | None:
        """Return the FORGE user associated with an email address."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, user_id: str) -> AuthUser | None:
        """Return an existing FORGE user by stable user ID."""
        raise NotImplementedError

    @abstractmethod
    def create(self, email: str, display_name: str) -> AuthUser:
        """Create and persist a new FORGE user."""
        raise NotImplementedError

    @abstractmethod
    def search(
        self,
        query: str,
        limit: int = 10,
    ) -> list[AuthUser]:
        """Search existing FORGE users by email or display name."""
        raise NotImplementedError
