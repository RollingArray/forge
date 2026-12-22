"""File: log_recovery.py

Generation Log Recovery

Author:
-------
Ranjoy Sen

Purpose:
--------
Repair incomplete records in the generation JSONL journal.

Responsibilities:
-----------------
- Detect incomplete trailing journal records.
- Reject malformed records before the journal tail.
- Truncate incomplete trailing records safely.
- Restore newline termination before subsequent appends.
"""

from __future__ import annotations

import json
import os
from pathlib import Path


class GenerationLogRecoveryMixin:
    """Provide incomplete-tail recovery for generation journals."""

    def _repair_incomplete_tail(self, event_path: Path) -> None:
        """Remove an incomplete final JSON record before another append."""

        if not event_path.exists():
            return

        raw = event_path.read_bytes()
        lines = raw.splitlines(keepends=True)
        last_nonempty = max(
            (
                index
                for index, line in enumerate(lines)
                if line.strip()
            ),
            default=-1,
        )

        offset = 0
        truncate_at = None

        for index, line in enumerate(lines):
            payload = line.rstrip(b"\r\n")

            if not payload.strip():
                offset += len(line)
                continue

            try:
                json.loads(payload.decode("utf-8"))
            except json.JSONDecodeError as exc:
                if index != last_nonempty:
                    raise ValueError(
                        f"Invalid generation journal entry at "
                        f"{event_path}:{index + 1}."
                    ) from exc

                truncate_at = offset
                break

            offset += len(line)

        if truncate_at is not None:
            with event_path.open("r+b") as handle:
                handle.truncate(truncate_at)
                handle.flush()
                os.fsync(handle.fileno())

        # A complete JSON record can survive a crash before its newline.
        # Terminate it before appending the next record.
        with event_path.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            if size == 0:
                return
            handle.seek(-1, os.SEEK_END)
            last_byte = handle.read(1)

        if last_byte != b"\n":
            with event_path.open("ab") as handle:
                handle.write(b"\n")
                handle.flush()
                os.fsync(handle.fileno())
