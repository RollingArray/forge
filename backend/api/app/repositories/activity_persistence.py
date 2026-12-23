"""
File: activity_persistence.py
Title: Activity Persistence Helpers

Author:
-------
Ranjoy Sen

Purpose:
--------
Manage JSONL activity records and their derived indexes.

Responsibilities:
-----------------
- Convert activity models to and from persisted records.
- Append and validate activity index entries.
- Rebuild indexes from authoritative event records.
- Repair incomplete JSONL event tails.
- Read indexed activity records efficiently.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from app.interfaces.activity import Activity


class ActivityPersistence:
    """Handle activity record serialization and index maintenance."""

    @staticmethod
    def _to_record(activity: Activity) -> dict[str, Any]:
        return {
            "activity_id": activity.activity_id,
            "owner_user_id": activity.owner_user_id,
            "actor_user_id": activity.actor_user_id,
            "type": activity.type,
            "title": activity.title,
            "description": activity.description,
            "timestamp": activity.timestamp.isoformat(),
            "data_model_id": activity.data_model_id,
            "job_id": activity.job_id,
            "metadata": activity.metadata or {},
        }

    @staticmethod
    def _append_index(
        index_path: Path,
        record: dict[str, Any],
    ) -> None:
        index_path.parent.mkdir(parents=True, exist_ok=True)

        payload = (
            json.dumps(record, separators=(",", ":")) + "\n"
        ).encode("utf-8")

        with index_path.open("ab") as index_file:
            index_file.write(payload)
            index_file.flush()
            os.fsync(index_file.fileno())

    def _ensure_index(
        self,
        event_path: Path,
        index_path: Path,
    ) -> None:
        """Rebuild an absent, incomplete or inconsistent index."""

        if not index_path.exists():
            self._rebuild_index(event_path, index_path)
            return

        event_size = event_path.stat().st_size

        try:
            expected_offset = 0

            with index_path.open("r", encoding="utf-8") as index_file:
                for line in index_file:
                    entry = json.loads(line)
                    offset = entry["offset"]
                    length = entry["length"]

                    if offset != expected_offset or length <= 0:
                        raise ValueError("Invalid activity index offsets.")

                    expected_offset += length

            if expected_offset != event_size:
                self._rebuild_index(event_path, index_path)

        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            self._rebuild_index(event_path, index_path)

    def _rebuild_index(
        self,
        event_path: Path,
        index_path: Path,
    ) -> None:
        """Reconstruct the index from authoritative event records."""

        index_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = index_path.with_suffix(".tmp")

        offset = 0

        with event_path.open("rb") as event_file:
            with temporary_path.open("wb") as index_file:
                while True:
                    line = event_file.readline()
                    if not line:
                        break

                    if not line.endswith(b"\n"):
                        break

                    record = json.loads(line.decode("utf-8"))

                    entry = {
                        "activity_id": record["activity_id"],
                        "timestamp": record["timestamp"],
                        "offset": offset,
                        "length": len(line),
                    }

                    index_file.write(
                        (
                            json.dumps(entry, separators=(",", ":"))
                            + "\n"
                        ).encode("utf-8")
                    )
                    offset += len(line)

                index_file.flush()
                os.fsync(index_file.fileno())

        temporary_path.replace(index_path)

    @staticmethod
    def _repair_event_tail(event_path: Path) -> None:
        """Remove an incomplete final JSONL record after an interrupted write."""

        if not event_path.exists():
            return

        with event_path.open("r+b") as event_file:
            event_file.seek(0, os.SEEK_END)
            size = event_file.tell()

            if size == 0:
                return

            event_file.seek(-1, os.SEEK_END)
            if event_file.read(1) == b"\n":
                return

            event_file.seek(0)
            content = event_file.read()
            last_newline = content.rfind(b"\n")
            valid_size = last_newline + 1

            event_file.truncate(valid_size)
            event_file.flush()
            os.fsync(event_file.fileno())

    @staticmethod
    def _read_index_entries(index_path: Path) -> list[dict[str, Any]]:
        """Read lightweight index metadata without loading event records."""

        entries: list[dict[str, Any]] = []

        with index_path.open("r", encoding="utf-8") as index_file:
            for line in index_file:
                entries.append(json.loads(line))

        return entries

    def _read_indexed_activities(
        self,
        event_path: Path,
        index_entries: list[dict[str, Any]],
    ) -> list[Activity]:
        """Read only the event records selected by the activity index."""

        activities: list[Activity] = []

        with event_path.open("rb") as event_file:
            for entry in index_entries:
                event_file.seek(entry["offset"])
                record_bytes = event_file.read(entry["length"])
                record = json.loads(record_bytes.decode("utf-8"))

                if record["activity_id"] != entry["activity_id"]:
                    raise ValueError(
                        "Activity index does not match its event record."
                    )

                activities.append(self._to_activity(record))

        return activities

    @staticmethod
    def _to_activity(record: dict[str, Any]) -> Activity:
        return Activity(
            activity_id=record["activity_id"],
            owner_user_id=record["owner_user_id"],
            actor_user_id=record["actor_user_id"],
            type=record["type"],
            title=record["title"],
            description=record["description"],
            timestamp=datetime.fromisoformat(record["timestamp"]),
            data_model_id=record.get("data_model_id"),
            job_id=record.get("job_id"),
            metadata=record.get("metadata", {}),
        )
