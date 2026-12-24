"""
File: __init__.py
Purpose: Expose population allocation operations.

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide the public population allocation package interface.

Responsibilities:
-----------------
- Expose the allocation entry point.
- Expose the population allocation result model.
- Keep allocation implementation details within the package.
- Provide a stable import boundary for allocation consumers.
"""

from app.models.population_allocation_status_model import (
    PopulationAllocationStatus,
)

from .allocator import allocate_population_target
from .models import PopulationAllocation

__all__ = [
    "allocate_population_target",
    "PopulationAllocation",
    "PopulationAllocationStatus",
]
