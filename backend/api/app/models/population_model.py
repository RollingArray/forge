"""Population Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Compatibility exports for population_model.

Responsibilities:
-----------------
- Re-export model definitions from their dedicated modules.
- Preserve established import paths for existing FORGE application code.
- Keep model ownership and implementation in the dedicated model modules."""

from app.models.population_target_request_model import PopulationTargetRequest
from app.models.accept_population_plan_request_model import AcceptPopulationPlanRequest
