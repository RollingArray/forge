"""File: json_activity_repository.py

JSON Activity Repository

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide append-only JSONL persistence for FORGE activity events.

Responsibilities:
-----------------
- Persist activity events in independently locked partitions.
- Retrieve recent activity by owner and data model.
- Maintain and rebuild activity indexes.
- Repair incomplete event-log tails.
- Convert between persisted records and activity models.
"""

import json
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator
from uuid import uuid4

from app.constants.activity import ActivityType
from app.core.data_paths import DATA_ROOT
from app.repositories.file_lock import file_lock_transaction
from app.repositories.activity_persistence import ActivityPersistence
from app.interfaces.activity import Activity
from app.interfaces.activity_repository import ActivityRepository

class JsonActivityRepository(ActivityRepository):
    """Persist activity events in independently locked JSONL partitions."""

    def __init__(self) -> None:
        self._persistence = ActivityPersistence()
        self._data_directory = (
            DATA_ROOT / "activity"
        )
        self._lock_directory = self._data_directory / ".locks"

    def create(
        self,
        owner_user_id: str,
        actor_user_id: str,
        activity_type: ActivityType,
        title: str,
        description: str,
        data_model_id: str | None = None,
        job_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Activity:
        """Append one authoritative event and its derived index entry."""

        activity = Activity(
            activity_id=str(uuid4()),
            owner_user_id=owner_user_id,
            actor_user_id=actor_user_id,
            type=activity_type.value,
            title=title.strip(),
            description=description.strip(),
            timestamp=datetime.now(timezone.utc),
            data_model_id=data_model_id,
            job_id=job_id,
            metadata=dict(metadata) if metadata is not None else {},
        )

        scope = "data_model" if data_model_id else "workspace"
        identity = data_model_id or owner_user_id
        year = activity.timestamp.strftime("%Y")
        month = activity.timestamp.strftime("%m")

        event_path, index_path = self._partition_paths(
            scope=scope,
            identity=identity,
            year=year,
            month=month,
        )

        with self._partition_lock(scope, identity, year, month):
            event_path.parent.mkdir(parents=True, exist_ok=True)
            index_path.parent.mkdir(parents=True, exist_ok=True)

            self._persistence._repair_event_tail(event_path)

            record = self._persistence._to_record(activity)
            payload = (
                json.dumps(
                    record,
                    separators=(",", ":"),
                    ensure_ascii=False,
                    allow_nan=False,
                ) + "\n"
            ).encode("utf-8")

            with event_path.open("ab") as event_file:
                offset = event_file.tell()
                event_file.write(payload)
                event_file.flush()
                os.fsync(event_file.fileno())

            index_record = {
                "activity_id": activity.activity_id,
                "timestamp": activity.timestamp.isoformat(),
                "offset": offset,
                "length": len(payload),
            }

            try:
                self._persistence._append_index(index_path, index_record)
            except OSError:
                # The event is authoritative. Recover the derived index
                # rather than losing an already-persisted event.
                self._persistence._rebuild_index(event_path, index_path)

        return activity

    def get_recent_by_owner_user_id(
        self,
        owner_user_id: str,
        limit: int = 10,
    ) -> list[Activity]:
        """Return workspace-scoped events for the specified owner."""

        if limit <= 0:
            return []

        return self._get_recent(
            scope="workspace",
            identity=owner_user_id,
            limit=limit,
        )

    def get_by_data_model_id(
        self,
        data_model_id: str,
        limit: int = 50,
    ) -> list[Activity]:
        """Return events shared by all authorized users of a data model."""

        if limit <= 0:
            return []

        return self._get_recent(
            scope="data_model",
            identity=data_model_id,
            limit=limit,
        )

    def _get_recent(
        self,
        scope: str,
        identity: str,
        limit: int,
    ) -> list[Activity]:
        partition_root = self._partition_root(scope, identity)
        if not partition_root.exists():
            return []

        event_files = sorted(
            partition_root.glob("events/*/*.jsonl"),
            reverse=True,
        )

        activities: list[Activity] = []

        for event_path in event_files:
            year = event_path.parent.name
            month = event_path.stem

            _, index_path = self._partition_paths(
                scope=scope,
                identity=identity,
                year=year,
                month=month,
            )

            with self._partition_lock(scope, identity, year, month):
                self._persistence._repair_event_tail(event_path)
                self._persistence._ensure_index(event_path, index_path)

                try:
                    index_entries = self._persistence._read_index_entries(index_path)
                    index_entries.sort(
                        key=lambda entry: (
                            datetime.fromisoformat(entry["timestamp"]),
                            entry["activity_id"],
                        ),
                        reverse=True,
                    )
                    selected_entries = index_entries[:limit]

                    partition_activities = self._persistence._read_indexed_activities(
                        event_path=event_path,
                        index_entries=selected_entries,
                    )
                except (ValueError, KeyError, TypeError, json.JSONDecodeError):
                    self._persistence._rebuild_index(event_path, index_path)
                    index_entries = self._persistence._read_index_entries(index_path)
                    index_entries.sort(
                        key=lambda entry: (
                            datetime.fromisoformat(entry["timestamp"]),
                            entry["activity_id"],
                        ),
                        reverse=True,
                    )
                    partition_activities = self._persistence._read_indexed_activities(
                        event_path=event_path,
                        index_entries=index_entries[:limit],
                    )

                activities.extend(partition_activities)

        activities.sort(
            key=lambda activity: (
                activity.timestamp,
                activity.activity_id,
            ),
            reverse=True,
        )

        return activities[:limit]

    def _partition_root(self, scope: str, identity: str) -> Path:
        identity_key = identity

        return self._data_directory / scope / identity_key

    def _partition_paths(
        self,
        scope: str,
        identity: str,
        year: str,
        month: str,
    ) -> tuple[Path, Path]:
        root = self._partition_root(scope, identity)

        return (
            root / "events" / year / f"{month}.jsonl",
            root / "index" / year / f"{month}.jsonl",
        )

    @contextmanager
    def _partition_lock(
        self,
        scope: str,
        identity: str,
        year: str,
        month: str,
    ) -> Iterator[None]:
        """Serialize a partition across threads, instances and processes."""

        lock_path = (
            self._lock_directory
            / f"{scope}-{identity}-{year}-{month}.lock"
        )

        with file_lock_transaction(lock_path):
            yield
