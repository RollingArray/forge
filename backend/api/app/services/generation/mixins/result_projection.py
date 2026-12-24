"""Generation Result Projection

Author:
-------
Ranjoy Sen

Purpose:
--------
Validates committed generation artifacts and projects completed entity progress into results.

Responsibilities:
-----------------
- Validate committed artifacts using the checkpoint store.
- Project completed entity progress from the persisted manifest.
- Reconcile result entity status with job and checkpoint state.
- Calculate entity progress from the verified generation state."""

from math import ceil

from app.models.generation_finalization_status_model import (
    GenerationFinalizationStatus,
)

from app.models.generation_model import (
    GenerationEntityProgress,
    GenerationEntityStatus,
)


def project_generation_entities(*, result, manifest, job, checkpoint_store):
    """Validate committed artifacts and project completed entity progress."""
    projected_entities = []

    for result_entity in result.entities:
                    entity_checkpoint = manifest.entities.get(
                        result_entity.entity_name
                    )

                    if entity_checkpoint is None:
                        raise RuntimeError(
                            f"Checkpoint entity '{result_entity.entity_name}' "
                            "is missing after generation."
                        )

                    finalization = entity_checkpoint.finalization

                    if (
                        entity_checkpoint.committed_rows
                        != entity_checkpoint.target_rows
                        or finalization.status != GenerationFinalizationStatus.COMMITTED
                        or finalization.output is None
                    ):
                        raise RuntimeError(
                            f"Entity '{result_entity.entity_name}' lacks "
                            "committed finalization evidence."
                        )

                    checkpoint_store.verify_artifact(
                        data_model_id=job.data_model_id,
                        job_id=job.job_id,
                        artifact=finalization.output,
                    )

                    projected_entities.append(
                        GenerationEntityProgress(
                            entity_name=result_entity.entity_name,
                            target_rows=entity_checkpoint.target_rows,
                            generated_rows=entity_checkpoint.committed_rows,
                            chunk_size=manifest.chunk_size,
                            completed_chunks=len(entity_checkpoint.chunks),
                            total_chunks=(
                                ceil(
                                    entity_checkpoint.target_rows
                                    / manifest.chunk_size
                                )
                                if entity_checkpoint.target_rows > 0
                                else 0
                            ),
                            status=GenerationEntityStatus.COMPLETED,
                            elapsed_seconds=result_entity.elapsed_seconds,
                            peak_memory_mb=result_entity.peak_memory_mb,
                            throughput_rows_per_second=(
                                result_entity.generated_rows
                                / result_entity.elapsed_seconds
                                if result_entity.elapsed_seconds
                                and result_entity.elapsed_seconds > 0
                                else None
                            ),
                            vocabulary_semantic_calls=list(
                                result_entity.vocabulary_semantic_calls
                            ),
                            chunks=result_entity.chunks,
                        )
                    )

    return projected_entities
