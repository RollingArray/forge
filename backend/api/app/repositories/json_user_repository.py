"""File: json_user_repository.py

JSON User Repository

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide JSON-backed persistence and retrieval of FORGE users.

Responsibilities:
-----------------
- Retrieve users by email address or identifier.
- Search users.
- Create users and update profile information.
- Normalize email addresses.
- Convert persisted records into authenticated user models.
"""


import json
from datetime import datetime, timezone
from uuid import uuid4

from app.core.data_paths import DATA_ROOT
from app.interfaces.auth_user import AuthUser
from app.interfaces.user_repository import UserRepository
from app.repositories.file_persistence import (
    atomic_write_text,
    generation_file_lock,
)

class JsonUserRepository(UserRepository):
    """Persist FORGE users in a local JSON store."""

    def __init__(self) -> None:
        self._file_path = DATA_ROOT / "users.json"

        self._ensure_store()

    def get_by_email(self, email: str) -> AuthUser | None:
        """Return an existing FORGE user by normalized email."""
        normalized_email = self._normalize_email(email)

        with generation_file_lock(self._file_path):
            data = self._read_data()

        for record in data["users"]:
            if record["email"] == normalized_email:
                return self._to_auth_user(record)

        return None

    def get_by_id(self, user_id: str) -> AuthUser | None:
        """Return an existing FORGE user by stable user ID."""
        normalized_user_id = user_id.strip()

        if not normalized_user_id:
            return None

        with generation_file_lock(self._file_path):
            data = self._read_data()

        for record in data["users"]:
            if record["user_id"] == normalized_user_id:
                return self._to_auth_user(record)

        return None

    def search(
        self,
        query: str,
        limit: int = 10,
    ) -> list[AuthUser]:
        """Search existing FORGE users by email or display name."""
        normalized_query = query.strip().lower()
        normalized_limit = max(1, min(limit, 50))

        if not normalized_query:
            return []

        with generation_file_lock(self._file_path):
            data = self._read_data()

        matches = [
            self._to_auth_user(record)
            for record in data["users"]
            if (
                normalized_query in record["email"].lower()
                or normalized_query in record["display_name"].lower()
            )
        ]

        return matches[:normalized_limit]

    def create(self, email: str, display_name: str) -> AuthUser:
        """Create and persist a new FORGE user."""
        normalized_email = self._normalize_email(email)

        with generation_file_lock(self._file_path):
            data = self._read_data()

            for record in data["users"]:
                if record["email"] == normalized_email:
                    return self._to_auth_user(record)

            user = AuthUser(
                user_id=str(uuid4()),
                email=normalized_email,
                display_name=display_name,
            )

            data["users"].append(
                {
                    "user_id": user.user_id,
                    "email": user.email,
                    "display_name": user.display_name,
                    "created_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                }
            )

            self._write_data(data)

        return user

    def update_profile(self, email: str, profile: dict) -> AuthUser:
        """Persist a validated corporate profile without changing FORGE ID."""
        normalized_email = self._normalize_email(email)

        with generation_file_lock(self._file_path):
            data = self._read_data()
            record = next(
                (
                    item for item in data["users"]
                    if item["email"] == normalized_email
                ),
                None,
            )

            if record is None:
                raise ValueError("FORGE user must exist before profile update.")

            record["ad_user_id"] = profile["userId"]
            record["ad_profile"] = profile
            record["display_name"] = profile["fullName"]
            self._write_data(data)
            return self._to_auth_user(record)

    def _ensure_store(self) -> None:
        """Ensure the FORGE user repository storage exists."""

        self._file_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with generation_file_lock(self._file_path):
            if not self._file_path.exists():
                self._write_data({"users": []})

    def _read_data(self) -> dict:
        """Read the complete JSON user store."""

        with generation_file_lock(self._file_path):
            self._ensure_store()

            with self._file_path.open(
                "r",
                encoding="utf-8",
            ) as file:
                return json.load(file)

    def _write_data(self, data: dict) -> None:
        """Atomically publish the JSON user store."""

        content = json.dumps(
            data,
            indent=2,
        ) + "\n"

        with generation_file_lock(self._file_path):
            atomic_write_text(
                self._file_path,
                content,
            )

    @staticmethod
    def _normalize_email(email: str) -> str:
        """Normalize an email address for repository lookup."""
        return email.strip().lower()

    @staticmethod
    def _to_auth_user(record: dict) -> AuthUser:
        """Convert a persisted record into a FORGE user."""
        return AuthUser(
            user_id=record["user_id"],
            email=record["email"],
            display_name=record["display_name"],
            employee_id=record.get("ad_user_id"),
            profile=record.get("ad_profile"),
        )
