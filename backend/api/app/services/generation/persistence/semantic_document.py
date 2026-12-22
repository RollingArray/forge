"""File: semantic_document.py

SemanticDocumentMixin

Author:
-------
Ranjoy Sen

Purpose:
--------
Manage semantic document persistence and retrieval.

Responsibilities:
-----------------
- Construct semantic field identities.
- Read and validate persisted documents.
- Write validated documents atomically.
- Retrieve complete and individual semantic records.
"""

from __future__ import annotations

from ._semantic_support import *


class SemanticDocumentMixin:
    @staticmethod
    def _field_key(entity_name: str, field_name: str) -> str:
        if not isinstance(entity_name, str) or not entity_name.strip():
            raise ValueError("entity_name must be a non-empty string.")

        if not isinstance(field_name, str) or not field_name.strip():
            raise ValueError("field_name must be a non-empty string.")

        return f"{entity_name}.{field_name}"

    def _read_document(
        self,
        path: Path,
        *,
        data_model_id: str,
        job_id: str,
    ) -> dict[str, Any] | None:
        try:
            raw_content = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        except (OSError, UnicodeDecodeError) as exc:
            raise SemanticStoreIntegrityError(
                f"Semantic state for job {job_id!r} exists but cannot "
                f"be read: {exc}"
            ) from exc

        try:
            document = json.loads(raw_content)
        except json.JSONDecodeError as exc:
            raise SemanticStoreIntegrityError(
                f"Semantic state for job {job_id!r} exists but cannot "
                f"be parsed: {exc}"
            ) from exc

        return self._validate_document(
            document,
            data_model_id=data_model_id,
            job_id=job_id,
        )

    def _write_document(
        self,
        path: Path,
        document: dict[str, Any],
        *,
        data_model_id: str,
        job_id: str,
    ) -> None:
        self._validate_document(
            document,
            data_model_id=data_model_id,
            job_id=job_id,
        )

        try:
            atomic_write_text(
                path,
                json.dumps(
                    document,
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                ),
            )
        except OSError as exc:
            raise SemanticStoreIntegrityError(
                f"Could not persist semantic state for job {job_id!r}: {exc}"
            ) from exc

    @staticmethod
    def _empty_document(
        data_model_id: str,
        job_id: str,
    ) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "data_model_id": data_model_id,
            "job_id": job_id,
            "fields": {},
        }

    def get_all(
        self,
        data_model_id: str,
        job_id: str,
    ) -> dict[str, Any]:
        """Load and validate all persisted semantic state for a job."""

        path = self._semantic_path(data_model_id, job_id)

        with generation_file_lock(path):
            document = self._read_document(
                path,
                data_model_id=data_model_id,
                job_id=job_id,
            )

        if document is None:
            return self._empty_document(data_model_id, job_id)

        return document

    def get(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        field_name: str,
    ) -> dict[str, Any] | None:
        """Return persisted state for one semantic field."""

        key = self._field_key(entity_name, field_name)
        document = self.get_all(data_model_id, job_id)
        record = document["fields"].get(key)

        if record is None:
            return None

        # Return a detached value so callers cannot mutate persisted state.
        return json.loads(json.dumps(record))
