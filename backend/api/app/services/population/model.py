"""
File: model.py
Title: FORGE Population Model Compatibility Facade

Author:
-------
Ranjoy Sen

Purpose:
--------
Preserve the public import path for population domain models.

Responsibilities:
-----------------
- Re-export the entity population interface and population enums.
- Maintain compatibility with existing population service imports.
- Keep domain model definitions centralized in app.interfaces and app.models.
"""

from app.interfaces.entity_population import EntityPopulation
from app.models.population_mode_model import PopulationMode
from app.models.population_status_model import PopulationStatus

__all__ = ["EntityPopulation", "PopulationMode", "PopulationStatus"]
