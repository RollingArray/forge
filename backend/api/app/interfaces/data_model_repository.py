"""
File: data_model_repository.py
Title: Data Model Repository Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define persistence operations for FORGE data models.

Responsibilities:
-----------------
- Specify data model creation and retrieval.
- Define owner-scoped and unrestricted identifier lookups.
- Specify updates to data model metadata.
- Define deletion of owner-managed data models.
"""

from abc import ABC, abstractmethod

from app.interfaces.data_model import DataModel


class DataModelRepository(ABC):
    """Persistence contract for FORGE data models."""

    @abstractmethod
    def create(
        self,
        owner_user_id: str,
        name: str,
        description: str,
        color: str,
        tags: list[str],
    ) -> DataModel:
        """Create and persist a data model."""
        raise NotImplementedError

    @abstractmethod
    def get_by_owner_user_id(
        self,
        owner_user_id: str,
    ) -> list[DataModel]:
        """Return data models owned by the specified user."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id_any(
        self,
        data_model_id: str,
    ):
        """Return a data model by ID without applying an owner filter."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(
        self,
        data_model_id: str,
        owner_user_id: str,
    ) -> DataModel | None:
        """Return a data model owned by the specified user."""
        raise NotImplementedError

    @abstractmethod
    def update(
        self,
        data_model_id: str,
        owner_user_id: str,
        name: str,
        description: str,
        color: str,
        tags: list[str],
    ) -> DataModel | None:
        """Update a data model owned by the specified user."""
        raise NotImplementedError

    @abstractmethod
    def delete(
        self,
        data_model_id: str,
        owner_user_id: str,
    ) -> bool:
        """Delete a data model owned by the specified user."""
        raise NotImplementedError
