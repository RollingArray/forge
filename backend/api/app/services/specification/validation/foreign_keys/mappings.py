"""
Foreign Key Mapping Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate field mappings and foreign-key consistency.

Responsibilities:
-----------------
- Validate source and target field references.
- Detect overlapping source assignments and duplicate mappings.
- Validate target identity and field type compatibility.
- Record valid foreign-key declarations and diagnostics.
"""


def validate_foreign_key_mapping(
    specification,
    entity_names,
    name,
    source_entity,
    target_entity,
    source_fields,
    target_fields,
    expected_name,
    valid,
    source_map,
    target_map,
    seen_source_fields,
    seen_mappings,
    valid_foreign_key_names,
    add,
) -> None:
    for field_name in source_fields:
        if field_name not in source_map:
            valid = False
            add('error', 'Foreign Key', 'Source field is missing', f'{expected_name}: source references unknown field {source_entity}.{field_name}.', source_entity, field_name)

    if source_entity in entity_names and all((isinstance(field_name, str) and field_name in source_map for field_name in source_fields)) and (len(source_fields) == len(set(source_fields))):
        overlapping_fields = []
        for field_name in source_fields:
            key = (source_entity, field_name)
            previous_fk = seen_source_fields.get(key)
            if previous_fk is not None:
                overlapping_fields.append((field_name, previous_fk))
            else:
                seen_source_fields[key] = name or expected_name
        if overlapping_fields:
            valid = False
            details = '; '.join((f"{source_entity}.{field_name} is already assigned by '{previous_fk}'" for field_name, previous_fk in overlapping_fields))
            add('error', 'Foreign Key', 'Overlapping source field assignments', f'{name or expected_name}: source fields conflict with another foreign key: {details}.', source_entity)

    for field_name in target_fields:
        if field_name not in target_map:
            valid = False
            add('error', 'Foreign Key', 'Target field is missing', f'{expected_name}: target references unknown field {target_entity}.{field_name}.', source_entity, field_name)

    target_identity = next((entity.get('identity', {}) for entity in specification.get('entities', []) if isinstance(entity, dict) and isinstance(entity.get('name'), str) and (entity['name'].strip() == target_entity)), {})

    target_identity_fields = target_identity.get('fields', []) if isinstance(target_identity, dict) else []

    if not target_identity_fields:
        valid = False
        add('error', 'Foreign Key', 'Target identity is missing', f"{expected_name}: target entity '{target_entity}' must define an identity.", source_entity)
    elif target_fields != target_identity_fields:
        valid = False
        add('error', 'Foreign Key', 'Target fields do not match target identity', f'{expected_name}: target fields must exactly match the target identity fields in the same order.', source_entity)

    mapping_key = (source_entity, tuple(source_fields), target_entity, tuple(target_fields))

    if mapping_key in seen_mappings:
        valid = False
        add('error', 'Foreign Key', 'Duplicate foreign key mapping', f'{expected_name}: duplicate foreign key mapping.', source_entity)

    seen_mappings.add(mapping_key)

    for source_field_name, target_field_name in zip(source_fields, target_fields):
        source_field = source_map.get(source_field_name)
        target_field = target_map.get(target_field_name)
        if source_field is None or target_field is None:
            continue
        if source_field.get('type') != target_field.get('type'):
            valid = False
            add('error', 'Foreign Key', 'Incompatible foreign key field types', f"{expected_name}: incompatible field types for {source_entity}.{source_field_name} ({source_field.get('type')}) and {target_entity}.{target_field_name} ({target_field.get('type')}).", source_entity, source_field_name)

    if valid:
        valid_foreign_key_names.add(name)
        add('passed', 'Foreign Key', 'Foreign key declaration is valid', f"Foreign key '{name}' maps {source_entity}.{', '.join(source_fields)} to {target_entity}.{', '.join(target_fields)}.", source_entity)
