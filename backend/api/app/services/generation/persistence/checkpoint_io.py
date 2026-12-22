"""File: checkpoint_io.py

Checkpoint Io

Author:
-------
Ranjoy Sen

Purpose:
--------
Locked checkpoint reads, writes and manifest transitions.

Responsibilities:
-----------------
- Read and validate persisted checkpoint manifests.
- Write checkpoint manifests atomically.
- Build validated checkpoint manifest transitions.
"""
from __future__ import annotations

from ._checkpoint_support import *


class CheckpointIOMixin:


    @staticmethod
    def _read_locked(
        path: Path,
    ) -> GenerationCheckpointManifest | None:
        try:
            content = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise PersistenceOperationError(
                f"Unable to read checkpoint '{path}': {exc}"
            ) from exc

        try:
            payload = json.loads(content)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise CheckpointCorruptError(
                f"Checkpoint contains invalid JSON: '{path}'."
            ) from exc

        if not isinstance(payload, dict):
            raise CheckpointCorruptError(
                f"Checkpoint root must be a JSON object: '{path}'."
            )

        try:
            return GenerationCheckpointManifest.model_validate(payload)
        except ValidationError as exc:
            raise CheckpointValidationError(
                f"Checkpoint violates the v2 persistence contract: '{path}': {exc}"
            ) from exc

    @staticmethod
    def _write_locked(
        path: Path,
        manifest: GenerationCheckpointManifest,
    ) -> None:
        try:
            payload = json.dumps(
                manifest.model_dump(mode="json"),
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
            )
            atomic_write_text(path, payload + "\n")
        except OSError as exc:
            raise PersistenceOperationError(
                f"Unable to persist checkpoint '{path}': {exc}"
            ) from exc

    @staticmethod
    def _updated_manifest(
        manifest: GenerationCheckpointManifest,
        *,
        entities: dict[str, GenerationEntityCheckpoint],
        attempt_id: str | None = None,
    ) -> GenerationCheckpointManifest:
        now = max(utc_now(), manifest.updated_at)

        try:
            payload = {
                **manifest.model_dump(mode="python"),
                "entities": entities,
                "updated_at": now,
            }
            if attempt_id is not None:
                payload["attempt_id"] = attempt_id

            return GenerationCheckpointManifest.model_validate(payload)
        except ValidationError as exc:
            raise CheckpointValidationError(
                f"Checkpoint transition violates the v2 contract: {exc}"
            ) from exc
