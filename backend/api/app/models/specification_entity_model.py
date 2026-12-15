"""Specification Entity Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Compatibility exports for specification_entity_model.

Responsibilities:
-----------------
- Re-export model definitions from their dedicated modules.
- Preserve established import paths for existing FORGE application code.
- Keep model ownership and implementation in the dedicated model modules."""

from __future__ import annotations

from app.models.population_scaling_model import PopulationScaling
from app.models.entity_population_model_model import EntityPopulationModel
from app.models.create_entity_request_model import CreateEntityRequest
from app.models.update_entity_request_model import UpdateEntityRequest
from app.models.update_entity_population_scaling_request_model import UpdateEntityPopulationScalingRequest
from app.models.update_entity_population_request_model import UpdateEntityPopulationRequest
from app.models.update_entity_identity_request_model import UpdateEntityIdentityRequest
