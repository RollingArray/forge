"""
File: accept_population_plan_request_model.py
Title: Accept Population Plan Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the request contract for accepting a proposed population plan.

Responsibilities:
-----------------
- Represent the accepted population counts by entity.
- Reject unexpected request properties through strict model configuration.
- Provide validated input for population plan acceptance workflows.
"""

from pydantic import BaseModel, ConfigDict, Field, field_validator

class AcceptPopulationPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    populations: dict[str, int]
