"""File: checkpoint_artifacts.py

Checkpoint Artifacts

Author:
-------
Ranjoy Sen

Purpose:
--------
Checkpoint artifact integrity verification.

Responsibilities:
-----------------
- Verify published artifact evidence.
- Resolve artifact paths within job directories.
- Validate artifact size and SHA-256 integrity.
"""
from __future__ import annotations

from ._checkpoint_support import *


class CheckpointArtifactMixin:


    def verify_artifact(
        self,
        *,
        data_model_id: str,
        job_id: str,
        artifact: GenerationArtifactEvidence,
    ) -> None:
        """Verify published artifact bytes against committed evidence."""
        self._verify_artifact(
            data_model_id=data_model_id,
            job_id=job_id,
            artifact=artifact,
        )

    def _verify_artifact(
        self,
        *,
        data_model_id: str,
        job_id: str,
        artifact: GenerationArtifactEvidence,
    ) -> None:
        """Verify evidence against the published file under this job."""

        job_directory = self._job_directory(data_model_id, job_id)
        candidate = job_directory.joinpath(*artifact.path.split("/"))

        try:
            resolved_root = job_directory.resolve(strict=True)
            resolved_file = candidate.resolve(strict=True)
            resolved_file.relative_to(resolved_root)
        except FileNotFoundError as exc:
            raise ArtifactIntegrityError(
                f"Published artifact is missing: '{artifact.path}'."
            ) from exc
        except (OSError, ValueError) as exc:
            raise ArtifactIntegrityError(
                f"Artifact path is invalid or outside the job directory: "
                f"'{artifact.path}'."
            ) from exc

        if not resolved_file.is_file():
            raise ArtifactIntegrityError(
                f"Artifact is not a regular file: '{artifact.path}'."
            )

        digest = hashlib.sha256()
        size_bytes = 0

        try:
            with resolved_file.open("rb") as handle:
                while block := handle.read(1024 * 1024):
                    size_bytes += len(block)
                    digest.update(block)
        except OSError as exc:
            raise ArtifactIntegrityError(
                f"Unable to verify artifact '{artifact.path}': {exc}"
            ) from exc

        if size_bytes != artifact.size_bytes:
            raise ArtifactIntegrityError(
                f"Artifact size mismatch for '{artifact.path}': "
                f"expected {artifact.size_bytes}, found {size_bytes}."
            )

        if digest.hexdigest() != artifact.sha256:
            raise ArtifactIntegrityError(
                f"Artifact SHA-256 mismatch for '{artifact.path}'."
            )
