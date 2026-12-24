"""
File: population_scaling_model.py
Title: Population Scaling

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the population scaling modes available to FORGE specification entities.

Responsibilities:
-----------------
- Represent fixed population behavior.
- Represent population behavior that scales with the dataset target.
- Provide string-valued enumeration members for API and specification contracts.
"""

from __future__ import annotations

from enum import Enum

class PopulationScaling(str, Enum):
    """Controls whether an entity may scale with the dataset target."""

    FIXED = "FIXED"
    SCALABLE = "SCALABLE"


POPULATION_SCALING_VALUES = frozenset(
    item.value for item in PopulationScaling
)
