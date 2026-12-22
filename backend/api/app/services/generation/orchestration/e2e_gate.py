"""File: e2e_gate.py

Generation E2E Gate

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides an optional filesystem-based synchronization gate for local
generation end-to-end tests.

Responsibilities:
-----------------
- Validate generation identifiers used in gate paths.
- Wait for explicitly requested chunk-boundary release markers.
- Publish reached markers for test coordination.
- Enforce a bounded wait using the configured timeout.
"""

import os
import re
import time
from pathlib import Path


_GENERATION_E2E_GATE_TIMEOUT_SECONDS = 60.0


def _wait_for_generation_e2e_gate(
    data_model_id: str,
    job_id: str,
    chunk_number: int,
) -> None:
    """Wait at an explicitly requested local E2E generation boundary."""
    gate_root = os.environ.get("FORGE_E2E_GENERATION_GATE_DIR")
    if not gate_root:
        return

    for component in (data_model_id, job_id):
        if (
            component in {".", ".."}
            or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", component) is None
        ):
            raise ValueError("Invalid generation E2E gate path component.")

    gate_directory = Path(gate_root) / data_model_id / job_id
    wait_marker = gate_directory / f"chunk-{chunk_number}.wait"
    if not wait_marker.is_file():
        return

    reached_marker = gate_directory / f"chunk-{chunk_number}.reached"
    release_marker = gate_directory / f"chunk-{chunk_number}.release"

    reached_marker.touch(exist_ok=True)
    deadline = time.monotonic() + _GENERATION_E2E_GATE_TIMEOUT_SECONDS

    while not release_marker.is_file():
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(
                "Timed out waiting for the generation E2E gate release "
                f"for {data_model_id}/{job_id}, chunk {chunk_number}."
            )
        time.sleep(min(0.05, remaining))
