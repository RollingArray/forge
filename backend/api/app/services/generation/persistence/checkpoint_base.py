"""File: checkpoint_base.py

Checkpoint Base

Author:
-------
Ranjoy Sen

Purpose:
--------
Generation checkpoint paths and initialization.

Responsibilities:
-----------------
- Initialize checkpoint storage location.
- Validate checkpoint path components.
- Resolve checkpoint and job directory paths.
- Create and retrieve checkpoint manifests.
"""
from __future__ import annotations

from ._checkpoint_support import *


class CheckpointBaseMixin:


    def __init__(self) -> None:
        self._root = (
            Path(__file__).resolve().parents[2]
            / "data"
            / "data_model"
        )

    @staticmethod
    def _validate_path_component(value: str, label: str) -> None:
        if (
            not isinstance(value, str)
            or not value
            or value in {".", ".."}
            or "/" in value
            or "\\" in value
            or any(ord(character) < 32 for character in value)
            or any(character in '<>:"|?*' for character in value)
            or value.endswith((" ", "."))
        ):
            raise ValueError(f"Invalid {label} path component.")

        windows_reserved_names = {
            "CON", "PRN", "AUX", "NUL",
            *(f"COM{i}" for i in range(1, 10)),
            *(f"LPT{i}" for i in range(1, 10)),
        }

        reserved_basename = value.split(".", 1)[0].upper()
        if reserved_basename in windows_reserved_names:
            raise ValueError(
                f"Invalid {label}: reserved Windows path component."
            )

    def _checkpoint_path(
        self,
        data_model_id: str,
        job_id: str,
    ) -> Path:
        self._validate_path_component(data_model_id, "data_model_id")
        self._validate_path_component(job_id, "job_id")

        return (
            self._root
            / data_model_id
            / "generation"
            / job_id
            / "checkpoint.json"
        )

    def _job_directory(
        self,
        data_model_id: str,
        job_id: str,
    ) -> Path:
        return self._checkpoint_path(
            data_model_id,
            job_id,
        ).parent

    def initialize(
        self,
        *,
        data_model_id: str,
        job_id: str,
        specification: dict[str, Any],
        seed: int,
        chunk_size: int,
        algorithm_version: str,
        attempt_id: str,
        entity_targets: dict[str, int],
    ) -> GenerationCheckpointManifest:
        """Create a new checkpoint without overwriting existing state."""

        path = self._checkpoint_path(data_model_id, job_id)

        now = utc_now()

        try:
            manifest = GenerationCheckpointManifest(
                schema_version=CHECKPOINT_SCHEMA_VERSION,
                data_model_id=data_model_id,
                job_id=job_id,
                specification_hash=compute_specification_hash(
                    specification
                ),
                seed=seed,
                chunk_size=chunk_size,
                algorithm_version=algorithm_version,
                attempt_id=attempt_id,
                entities={
                    name: GenerationEntityCheckpoint(
                        target_rows=target_rows,
                    )
                    for name, target_rows in sorted(
                        entity_targets.items()
                    )
                },
                created_at=now,
                updated_at=now,
            )
        except ValidationError as exc:
            raise CheckpointValidationError(
                f"Initial checkpoint is invalid: {exc}"
            ) from exc

        path.parent.mkdir(parents=True, exist_ok=True)

        with generation_file_lock(path):
            if path.exists():
                raise FileExistsError(
                    f"Checkpoint already exists for job '{job_id}'."
                )

            self._write_locked(path, manifest)

        return manifest

    def get(
        self,
        data_model_id: str,
        job_id: str,
    ) -> GenerationCheckpointManifest | None:
        """Read and strictly validate the persisted manifest.

        None means only that the checkpoint file does not exist.
        Corrupt or inaccessible files are never treated as missing.
        """

        path = self._checkpoint_path(data_model_id, job_id)

        with generation_file_lock(path):
            manifest = self._read_locked(path)

        if manifest is None:
            return None

        if (
            manifest.data_model_id != data_model_id
            or manifest.job_id != job_id
        ):
            raise CheckpointIdentityMismatchError(
                "Checkpoint identity does not match its requested location."
            )

        return manifest
