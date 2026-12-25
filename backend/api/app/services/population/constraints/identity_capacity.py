"""Identity capacity analysis for population constraints.

Author:
-------
Ranjoy Sen

Purpose:
--------
Calculate local and foreign-key-backed identity capacity for population constraints.

Responsibilities:
-----------------
- Calculate finite capacity for locally generated identity fields.
- Identify unbounded sequential identity components.
- Resolve identity components backed by parent foreign keys.
- Report unsupported identity configurations and incomplete coverage.
- Populate identity-capacity analysis results.
"""

from __future__ import annotations
from app.constants import specification_vocabulary as specification_codes

from decimal import Decimal, InvalidOperation
from typing import Any

from app.constants import diagnostic_vocabulary as diagnostic_codes
from app.constants.specification_vocabulary import INTEGER_DISTRIBUTIONS

from .models import (
    ConstraintAnalysis,
    IdentityCapacity,
    IdentityComponent,
)


def _diagnostic(
    result: ConstraintAnalysis,
    code: str,
    severity: str,
    message: str,
    subject: str,
) -> None:
    result.diagnostics.append({
        "code": code,
        "severity": severity,
        "message": message,
        "subject": subject,
    })


def _local_identity_capacity(field_spec: dict[str, Any]) -> int | None:
    """Return finite local identity capacity, or None for sequential IDs."""
    identity = field_spec.get("identity") or {}
    generation = field_spec.get("generation") or {}

    if (
        field_spec.get("type") == specification_codes.FIELD_TYPE_IDENTIFIER
        and identity.get("strategy") == specification_codes.IDENTITY_STRATEGY_SEQUENTIAL_ID
    ):
        return None

    strategy = generation.get("strategy")
    distribution = generation.get("distribution")
    parameters = generation.get("parameters") or {}

    if strategy == specification_codes.GENERATION_STRATEGY_RANDOM and distribution == specification_codes.DISTRIBUTION_CATEGORICAL:
        values = parameters.get("values")
        if not isinstance(values, list) or not values:
            raise ValueError(
                "CATEGORICAL identity requires a non-empty values list."
            )
        try:
            return len(dict.fromkeys(values))
        except TypeError:
            raise ValueError(
                "CATEGORICAL identity values must be hashable."
            ) from None

    if (
        field_spec.get("type") == specification_codes.FIELD_TYPE_INTEGER
        and strategy == specification_codes.GENERATION_STRATEGY_RANDOM
        and distribution in INTEGER_DISTRIBUTIONS
    ):
        minimum = parameters.get("minimum")
        maximum = parameters.get("maximum")

        if (
            minimum is None or maximum is None
            or isinstance(minimum, bool) or isinstance(maximum, bool)
        ):
            raise ValueError(
                "INTEGER identity requires numeric minimum and maximum bounds."
            )

        try:
            low = Decimal(str(minimum))
            high = Decimal(str(maximum))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("INTEGER identity has invalid numeric bounds.") from None

        if not low.is_finite() or not high.is_finite():
            raise ValueError("INTEGER identity bounds must be finite.")
        if low != low.to_integral_value() or high != high.to_integral_value():
            raise ValueError("INTEGER identity bounds must be whole numbers.")
        if low > high:
            raise ValueError("INTEGER identity minimum exceeds maximum.")

        return int(high - low + 1)

    raise ValueError(
        "Unsupported locally generated identity configuration for field "
        f"{field_spec.get('name', '<unknown>')}."
    )



def analyze_identity_capacities(
    entity_map: dict[str, dict[str, Any]],
    fk_records: list[dict[str, Any]],
    result: ConstraintAnalysis,
) -> None:
    """Populate identity capacities and related diagnostics."""
    for entity_name, entity in entity_map.items():
        identity = entity.get("identity") or {}
        identity_fields = identity.get("fields") or []

        if not identity_fields:
            result.identity_capacities.append(
                IdentityCapacity(entity_name, (), 1, (), True, True)
            )
            continue

        if (
            not isinstance(identity_fields, list)
            or any(not isinstance(item, str) for item in identity_fields)
            or len(set(identity_fields)) != len(identity_fields)
        ):
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_INVALID_IDENTITY_FIELDS, "ERROR",
                "Identity fields must be a unique list of field names.", entity_name,
            )
            result.identity_capacities.append(
                IdentityCapacity(entity_name, (), 1, (), False, False)
            )
            continue

        fields = entity.get("fields") or []
        fields_by_name = {
            item["name"]: item
            for item in fields
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        }

        identity_set = set(identity_fields)
        components: list[IdentityComponent] = []
        covered: set[str] = set()
        parent_entities: list[str] = []
        finite_multiplier = 1
        unbounded = False
        supported = True

        entity_fks = [
            fk for fk in fk_records if fk["child"] == entity_name
        ]

        for fk in entity_fks:
            child_fields = set(fk["child_fields"])
            overlap = child_fields & identity_set

            if (
                len(fk["child_fields"]) > 1
                and overlap
                and not child_fields.issubset(identity_set)
            ):
                supported = False
                _diagnostic(
                    result, diagnostic_codes.DIAGNOSTIC_PARTIAL_COMPOSITE_IDENTITY_FK, "ERROR",
                    "A composite FK partially overlaps the child identity. "
                    "The generation identity allocator cannot safely model it.",
                    fk["name"],
                )
                continue

            if not child_fields.issubset(identity_set):
                continue

            if covered & child_fields:
                supported = False
                _diagnostic(
                    result, diagnostic_codes.DIAGNOSTIC_OVERLAPPING_IDENTITY_COMPONENTS, "ERROR",
                    "Multiple foreign keys cover the same identity fields.",
                    fk["name"],
                )
                continue

            components.append(IdentityComponent(
                "FOREIGN_KEY",
                fk["child_fields"],
                fk["parent"],
                fk["parent_fields"],
                None,
            ))
            covered.update(child_fields)

            # Preserve repetitions: each FK is an independent identity
            # component, even when multiple components reference the same
            # parent entity. Capacity is the product of these keyspaces.
            parent_entities.append(fk["parent"])

        diagnosed_identity_fields: set[str] = set()

        for field_name in identity_fields:
            if field_name in covered:
                continue

            field_spec = fields_by_name.get(field_name)
            if field_spec is None:
                supported = False
                diagnosed_identity_fields.add(field_name)
                _diagnostic(
                    result, diagnostic_codes.DIAGNOSTIC_IDENTITY_FIELD_MISSING, "ERROR",
                    f"Identity field {field_name!r} is missing from entity fields.",
                    entity_name,
                )
                continue

            try:
                capacity = _local_identity_capacity(field_spec)
            except ValueError as exc:
                supported = False
                diagnosed_identity_fields.add(field_name)
                _diagnostic(
                    result, diagnostic_codes.DIAGNOSTIC_UNSUPPORTED_LOCAL_IDENTITY, "ERROR",
                    str(exc), f"{entity_name}.{field_name}",
                )
                continue

            components.append(
                IdentityComponent("LOCAL", (field_name,), capacity=capacity)
            )
            covered.add(field_name)

            if capacity is None:
                unbounded = True
            else:
                finite_multiplier *= capacity

        unexplained_identity_fields = (
            identity_set - covered - diagnosed_identity_fields
        )
        if unexplained_identity_fields:
            supported = False
            _diagnostic(
                result, diagnostic_codes.DIAGNOSTIC_IDENTITY_COVERAGE_INCOMPLETE, "ERROR",
                "Generation identity components do not cover every declared identity field.",
                entity_name,
            )

        result.identity_capacities.append(IdentityCapacity(
            entity_name,
            tuple(components),
            finite_multiplier,
            tuple(parent_entities),
            unbounded,
            supported,
        ))

