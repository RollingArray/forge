"""generation_analysis_progress_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the latest observable progress snapshot for an analysis run.

Responsibilities:
-----------------
- Represent the current analysis stage and lifecycle status.
- Expose optional entity-level progress counts and units.
- Record the timestamp of the latest progress update."""

from datetime import datetime, timezone

from typing import Literal

from pydantic import Field

from app.models.persistence_model import PersistenceModel

class GenerationAnalysisProgress(PersistenceModel):
    """Latest observable progress snapshot for one analysis run."""

    stage: str = Field(min_length=1, max_length=100)
    status: Literal["STARTED", "PROGRESS", "COMPLETED", "FAILED"]
    message: str = Field(min_length=1, max_length=500)
    entity: str | None = Field(default=None, max_length=200)
    completed: int | None = Field(default=None, ge=0)
    total: int | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, max_length=40)
    updated_at: datetime

    @classmethod
    def create(cls, **values):
        values.setdefault("updated_at", datetime.now(timezone.utc))
        return cls(**values)
