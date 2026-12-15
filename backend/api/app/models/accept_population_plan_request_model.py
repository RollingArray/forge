"""Accept Population Plan Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the AcceptPopulationPlanRequest data model used by FORGE.

Responsibilities:
-----------------
- Declare typed model fields: populations.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

class AcceptPopulationPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    populations: dict[str, int]
