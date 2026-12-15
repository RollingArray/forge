"""Population Scaling Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Controls whether an entity may scale with the dataset target.

Responsibilities:
-----------------
- Define the model's domain values and configuration behavior.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from __future__ import annotations

from enum import Enum

class PopulationScaling(str, Enum):
    """Controls whether an entity may scale with the dataset target."""

    FIXED = "FIXED"
    SCALABLE = "SCALABLE"
