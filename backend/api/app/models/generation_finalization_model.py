"""generation_finalization_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines finalization state and output evidence for one entity.

Responsibilities:
-----------------
- Represent the entity output publication status.
- Reference the consolidated output artifact when available.
- Provide durable finalization information for checkpoint recovery."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.models.persistence_model import PersistenceModel
from app.models.generation_artifact_evidence_model import GenerationArtifactEvidence
from app.models.generation_finalization_status_model import GenerationFinalizationStatus


class GenerationFinalization(PersistenceModel):
    """Finalization state and evidence for one entity."""

    status: GenerationFinalizationStatus = GenerationFinalizationStatus.PENDING
    output: GenerationArtifactEvidence | None = None

    @model_validator(mode="after")
    def validate_output_for_status(self) -> GenerationFinalization:
        if self.status == GenerationFinalizationStatus.COMMITTED:
            if self.output is None:
                raise ValueError(
                    "Committed finalization requires consolidated output evidence."
                )
        elif self.output is not None:
            raise ValueError(
                "Consolidated output evidence is only valid for committed finalization."
            )

        return self
