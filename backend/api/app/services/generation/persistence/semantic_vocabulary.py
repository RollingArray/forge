"""File: semantic_vocabulary.py

SemanticVocabularyMixin

Author:
-------
Ranjoy Sen

Purpose:
--------
Persist reusable semantic vocabularies.

Responsibilities:
-----------------
- Validate vocabulary values before persistence.
- Create semantic vocabulary records.
- Prevent silent replacement of existing vocabularies.
- Persist vocabulary changes under filesystem locks.
"""

from __future__ import annotations

from ._semantic_support import *


class SemanticVocabularyMixin:
    def save_vocabulary(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        field_name: str,
        values: list[str],
    ) -> None:
        """Persist a finite vocabulary without allowing silent replacement."""

        key = self._field_key(entity_name, field_name)
        validated_values = self._validate_values(key=key, values=values)

        if not validated_values:
            raise SemanticStoreIntegrityError(
                f"VOCABULARY semantic values cannot be empty for {key!r}."
            )

        path = self._semantic_path(data_model_id, job_id)
        path.parent.mkdir(parents=True, exist_ok=True)

        with generation_file_lock(path):
            document = self._read_document(
                path,
                data_model_id=data_model_id,
                job_id=job_id,
            )
            if document is None:
                document = self._empty_document(data_model_id, job_id)

            fields = dict(document["fields"])
            current = fields.get(key)

            new_record = {
                "entity_name": entity_name,
                "field_name": field_name,
                "mode": SEMANTIC_MODE_VOCABULARY,
                "values": list(validated_values),
            }

            if current is not None:
                if current != new_record:
                    raise SemanticStoreIntegrityError(
                        f"Conflicting semantic state already exists "
                        f"for {key!r}; vocabulary replacement is not allowed."
                    )
                return

            fields[key] = new_record
            updated = {
                **document,
                "fields": fields,
            }

            self._write_document(
                path,
                updated,
                data_model_id=data_model_id,
                job_id=job_id,
            )
