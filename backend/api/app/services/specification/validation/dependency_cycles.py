"""
Foreign-Key Dependency Cycle Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Detect cycles in foreign-key entity generation dependencies.

Responsibilities:
-----------------
- Collect valid entity names and foreign-key dependencies.
- Resolve the dependency order deterministically.
- Report dependency cycles through the supplied finding callback.
"""

from app.services.shared.dependency.ordering import (
    DependencyCycleError,
    resolve_dependency_order,
)


def validate_dependency_cycles(specification: dict, add) -> None:
    """Reject FK dependency graphs that cannot be topologically ordered."""

    entities = specification.get("entities", [])
    foreign_keys = specification.get("foreign_keys", [])

    entity_names = {
        entity.get("name")
        for entity in entities
        if isinstance(entity, dict)
        and isinstance(entity.get("name"), str)
        and entity.get("name")
    }

    dependencies: list[tuple[str, str]] = []

    for foreign_key in foreign_keys:
        if not isinstance(foreign_key, dict):
            continue

        source = foreign_key.get("source")
        target = foreign_key.get("target")

        if not isinstance(source, dict) or not isinstance(target, dict):
            continue

        child = source.get("entity")
        parent = target.get("entity")

        if (
            isinstance(child, str)
            and isinstance(parent, str)
            and child in entity_names
            and parent in entity_names
        ):
            dependencies.append((parent, child))

    try:
        resolve_dependency_order(
            sorted(entity_names),
            dependencies,
        )
    except DependencyCycleError as exc:
        add(
            "error",
            "Foreign Key",
            "Foreign-key dependency cycle detected",
            (
                "FORGE cannot establish a valid generation order because "
                "the foreign-key dependency graph contains a cycle "
                f"involving: {', '.join(exc.unresolved_entities)}. "
                "Revise the dependencies so parent entities can be "
                "generated before their dependent child entities."
            ),
        )
