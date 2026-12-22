"""
Foreign Key Structure Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate foreign-key declarations and normalize their endpoints.

Responsibilities:
-----------------
- Validate foreign-key object and endpoint structures.
- Validate foreign-key names and entity references.
- Validate source and target field declarations.
- Prepare normalized values for mapping validation.
"""


def validate_foreign_key_structure(
    foreign_key,
    entity_names,
    name_counts,
    seen_names,
    field_maps,
    add,
) -> tuple | None:
    if not isinstance(foreign_key, dict):
        add('error', 'Foreign Key', 'Invalid foreign key definition', 'Every foreign key must be an object.')
        return None

    name = str(foreign_key.get('name', '')).strip()

    source = foreign_key.get('source')

    target = foreign_key.get('target')

    if not isinstance(source, dict):
        add('error', 'Foreign Key', 'Invalid foreign key source', f"Foreign key '{name or 'unnamed'}' must define source as an object containing entity and fields.")
        return None

    if not isinstance(target, dict):
        add('error', 'Foreign Key', 'Invalid foreign key target', f"Foreign key '{name or 'unnamed'}' must define target as an object containing entity and fields.", str(source.get('entity', '')).strip() or None)
        return None

    source_entity_value = source.get('entity')

    target_entity_value = target.get('entity')

    if not isinstance(source_entity_value, str):
        add('error', 'Foreign Key', 'Invalid source entity', f"Foreign key '{name or 'unnamed'}' must define source.entity as a string.")
        return None

    if not isinstance(target_entity_value, str):
        add('error', 'Foreign Key', 'Invalid target entity', f"Foreign key '{name or 'unnamed'}' must define target.entity as a string.", source_entity_value.strip() or None)
        return None

    source_entity = source_entity_value.strip()

    target_entity = target_entity_value.strip()

    source_fields = source.get('fields')

    target_fields = target.get('fields')

    if not isinstance(source_fields, list) or not source_fields or (not all((isinstance(field, str) and field.strip() for field in source_fields))) or (not isinstance(target_fields, list)) or (not target_fields) or (not all((isinstance(field, str) and field.strip() for field in target_fields))):
        add('error', 'Foreign Key', 'Invalid foreign key fields', f"Foreign key '{name or 'unnamed'}' must define non-empty source.fields and target.fields arrays containing field names.", source_entity or None)
        return None

    expected_name = f'FK_{source_entity}_{target_entity}'

    valid = True

    if not name:
        valid = False
        add('error', 'Foreign Key', 'Foreign key name is missing', 'Foreign key name must be a non-empty string.', source_entity or None)

    if name and name_counts.get(name, 0) > 1:
        valid = False
        if name not in seen_names:
            add('error', 'Foreign Key', 'Duplicate foreign key name', f"Foreign key '{name}' is defined more than once.", source_entity or None)
    elif name and name in seen_names:
        valid = False
        add('error', 'Foreign Key', 'Duplicate foreign key name', f"Foreign key '{name}' is defined more than once.", source_entity or None)

    seen_names.add(name)

    if source_entity not in entity_names:
        valid = False
        add('error', 'Foreign Key', 'Unknown source entity', f"Foreign key references unknown source entity '{source_entity}'.", source_entity or None)

    if target_entity not in entity_names:
        valid = False
        add('error', 'Foreign Key', 'Unknown target entity', f"Foreign key references unknown target entity '{target_entity}'.", source_entity or None)

    if source_entity == target_entity and source_entity:
        valid = False
        add('error', 'Foreign Key', 'Invalid self-referencing foreign key', f"Foreign key '{name or expected_name}' must have different source and target entities.", source_entity)

    if not isinstance(source_fields, list) or not source_fields or (not isinstance(target_fields, list)) or (not target_fields):
        valid = False
        add('error', 'Foreign Key', 'Foreign key fields are missing', f'{expected_name}: source and target fields must contain at least one field.', source_entity or None)
        return None

    if len(source_fields) != len(target_fields):
        valid = False
        add('error', 'Foreign Key', 'Foreign key field counts do not match', f'{expected_name}: source and target field counts must match.', source_entity or None)

    if len(source_fields) != len(set(source_fields)):
        valid = False
        add('error', 'Foreign Key', 'Duplicate source field', f'{expected_name}: source fields must not contain duplicates.', source_entity or None)

    if len(target_fields) != len(set(target_fields)):
        valid = False
        add('error', 'Foreign Key', 'Duplicate target field', f'{expected_name}: target fields must not contain duplicates.', source_entity or None)

    source_map = field_maps.get(source_entity, {})

    target_map = field_maps.get(target_entity, {})

    return (
        name,
        source_entity,
        target_entity,
        source_fields,
        target_fields,
        expected_name,
        valid,
        source_map,
        target_map,
    )
