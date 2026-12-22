"""
Specification Input Normalization

Author:
-------
Ranjoy Sen

Purpose:
--------
Normalize specification collections before structural validation.

Responsibilities:
-----------------
- Validate the specification object and collection structures.
- Normalize entity, foreign-key, relationship and constraint collections.
- Normalize dependencies, statistical behavior and scenarios.
"""

def normalize_validation_input(specification, add):
    if not isinstance(specification, dict):
        add(
            "error",
            "Specification",
            "Invalid specification structure",
            "The specification must be an object.",
        )
        specification = {}

    entities = specification.get("entities", [])
    if not isinstance(entities, list):
        add(
            "error",
            "Specification",
            "Invalid entities collection",
            "The specification entities value must be a list.",
        )
        entities = []

    if not entities:
        add(
            "error",
            "Specification",
            "No entities defined",
            "The specification must contain at least one entity.",
        )

    valid_entities = []
    for index, entity in enumerate(entities, start=1):
        if not isinstance(entity, dict):
            add(
                "error",
                "Entity",
                "Invalid entity definition",
                f"Entity entry {index} must be an object.",
            )
            continue
        valid_entities.append(entity)

    entities = valid_entities

    foreign_keys = specification.get("foreign_keys", [])
    if not isinstance(foreign_keys, list):
        add(
            "error",
            "Foreign Key",
            "Invalid foreign key collection",
            "The foreign_keys value must be a list.",
        )
        foreign_keys = []

    relationships = specification.get("relationships", [])
    if not isinstance(relationships, list):
        add(
            "error",
            "Relationship",
            "Invalid relationship collection",
            "The relationships value must be a list.",
        )
        relationships = []

    constraints = specification.get("constraints", [])
    if not isinstance(constraints, list):
        add(
            "error",
            "Constraint",
            "Invalid constraint collection",
            "The constraints value must be a list.",
        )
        constraints = []

    additional_sections = (
        ("dependencies", "Dependency"),
        ("statistical_behavior", "Statistical behavior"),
        ("scenarios", "Scenario"),
    )
    normalized_additional_sections = {}

    for section_name, label in additional_sections:
        section = specification.get(section_name, [])

        if not isinstance(section, list):
            add(
                "error",
                "Specification",
                f"Invalid {section_name} collection",
                f"The {section_name} value must be a list of objects.",
            )
            section = []

        normalized_additional_sections[section_name] = section

        for index, item in enumerate(section, start=1):
            if not isinstance(item, dict):
                add(
                    "error",
                    "Specification",
                    f"Invalid {label.lower()} definition",
                    f"{section_name} entry {index} must be an object.",
                )

    specification = {
        **specification,
        "entities": entities,
        "foreign_keys": foreign_keys,
        "relationships": relationships,
        "constraints": constraints,
        **normalized_additional_sections,
    }
    return (specification, entities)
