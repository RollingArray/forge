"""
File: progress.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides safe progress reporting for validation operations.

Responsibilities:
-----------------
- Build structured progress payloads.
- Invoke optional progress callbacks.
- Prevent telemetry failures from interrupting validation.
"""
from __future__ import annotations

from typing import Any, Callable


def create_progress_reporter(
    progress_callback: Callable[..., None] | None,
) -> Callable[..., None]:
    def report_progress(
        *,
        stage: str,
        status: str,
        message: str,
        entity: str | None = None,
    ) -> None:
        """Report progress without allowing telemetry to affect validation."""
        if progress_callback is None:
            return

        payload = {
            "stage": stage,
            "status": status,
            "message": message,
        }
        if entity is not None:
            payload["entity"] = entity

        try:
            progress_callback(**payload)
        except Exception:
            # Progress reporting must never interrupt validation.
            return

    return report_progress
