"""Executor UNIQUE Semantic Recovery

Author:
-------
Ranjoy Sen

Purpose:
--------
Reconciles UNIQUE semantic assignments with committed generation artifacts.

Responsibilities:
-----------------
- Validate persisted UNIQUE semantic assignments and row positions.
- Recover missing assignments from committed artifacts.
- Detect conflicts and persist recovered assignments.
"""

from __future__ import annotations

from app.services.generation.artifacts.reader import GenerationArtifactReader
from app.services.generation.execution.executor_errors import GenerationExecutionError
from app.services.generation.persistence.semantic_store import GenerationSemanticStore


class ExecutorUniqueSemanticRecovery:
    """Reconcile persisted UNIQUE assignments with committed artifacts."""

    def __init__(
        self,
        *,
        semantic_store: GenerationSemanticStore,
        artifact_reader: GenerationArtifactReader,
    ) -> None:
        self._semantic_store = semantic_store
        self._artifact_reader = artifact_reader

    def recover(
        self,
        *,
        data_model_id: str,
        job_id: str,
        entity_name: str,
        field_name: str,
        target_rows: int,
    ) -> dict[int, str]:
        """Return validated assignments, recovering values from artifacts."""

        values_by_row = self._semantic_store.get_unique_values(
            data_model_id=data_model_id,
            job_id=job_id,
            entity_name=entity_name,
            field_name=field_name,
        )

        if not isinstance(values_by_row, dict):
            raise GenerationExecutionError(
                f"Invalid UNIQUE semantic state for {entity_name}.{field_name}."
            )

        values_by_row = dict(values_by_row)

        if any(
            isinstance(row_index, bool)
            or not isinstance(row_index, int)
            or row_index < 0
            or row_index >= target_rows
            for row_index in values_by_row
        ):
            raise GenerationExecutionError(
                f"UNIQUE semantic state contains an invalid row "
                f"position for {entity_name}.{field_name}."
            )

        recovered_values: dict[int, str] = {}

        try:
            for row_index, row in self._artifact_reader.iter_entity_rows(
                data_model_id=data_model_id,
                job_id=job_id,
                entity_name=entity_name,
            ):
                if field_name not in row:
                    raise GenerationExecutionError(
                        f"Committed artifact is missing "
                        f"{entity_name}.{field_name}."
                    )

                value = row[field_name]

                if not isinstance(value, str) or not value.strip():
                    raise GenerationExecutionError(
                        f"Committed artifact contains a blank or invalid "
                        f"UNIQUE value for {entity_name}.{field_name} "
                        f"at row {row_index}."
                    )

                existing_value = values_by_row.get(row_index)

                if existing_value is not None and existing_value != value:
                    raise GenerationExecutionError(
                        f"Semantic store conflicts with committed artifact "
                        f"for {entity_name}.{field_name} at row {row_index}."
                    )

                if existing_value is None:
                    recovered_values[row_index] = value

        except GenerationExecutionError:
            raise
        except Exception as exc:
            raise GenerationExecutionError(
                f"Could not reconcile UNIQUE semantic state for "
                f"{entity_name}.{field_name}: {exc}"
            ) from exc

        if recovered_values:
            try:
                self._semantic_store.commit_unique_values(
                    data_model_id=data_model_id,
                    job_id=job_id,
                    entity_name=entity_name,
                    field_name=field_name,
                    values_by_row=recovered_values,
                )
            except Exception as exc:
                raise GenerationExecutionError(
                    f"Could not recover UNIQUE semantic values for "
                    f"{entity_name}.{field_name}: {exc}"
                ) from exc

            values_by_row.update(recovered_values)

        return values_by_row
