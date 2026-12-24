"""File: preflight.py

Population Allocation Specification Preflight

Author:
-------
Ranjoy Sen

Purpose:
--------
Assess specification readiness before population allocation.

Responsibilities:
-----------------
- Check structural validity of allocation specifications.
- Check allocator support for relationship and identity semantics.
- Return actionable preflight diagnostics.
"""

from __future__ import annotations

from typing import Any

from app.models.relationship_resolution_status_model import RelationshipResolutionStatus

from ..constraints.analysis import analyze_specification_constraints


def analyze_allocation_preflight(
    specification: dict[str, Any],
) -> tuple[Any, str | None, tuple[str, ...]]:
    analysis = analyze_specification_constraints(specification)

    if not analysis.structurally_valid:
        messages = tuple(
            item.get("message", str(item))
            if isinstance(item, dict)
            else str(item)
            for item in analysis.diagnostics
        )
        return (
            analysis,
            "The specification has structural errors; allocation cannot be verified.",
            messages,
        )

    if not analysis.allocation_supported:
        messages = tuple(
            item.reason
            for item in analysis.relationships
            if item.status != RelationshipResolutionStatus.MAPPED and item.reason
        )
        return (
            analysis,
            "The specification contains relationship or identity semantics "
            "that the allocator cannot currently establish.",
            messages,
        )

    return analysis, None, ()
