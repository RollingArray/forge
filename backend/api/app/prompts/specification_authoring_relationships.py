"""
File: specification_authoring_relationships.py
Title: Specification Relationships and Constraints

Author:
-------
Ranjoy Sen

Purpose:
--------
Define relationship, foreign-key and constraint requirements.

Responsibilities:
-----------------
- Define relationship endpoints and cardinality.
- Specify foreign-key mapping structures.
- Define constraint compatibility requirements.
- Preserve canonical collection formats.
"""

SPECIFICATION_AUTHORING_RELATIONSHIPS = """RELATIONSHIPS AND FOREIGN KEYS
- A relationship's source and target are strings in ENTITY.FIELD format.
  They must never be nested objects.
- A relationship uses this structure:
  {
    "source": "ENTITY_A.FIELD_A_ID",
    "target": "ENTITY_B.FIELD_B_ID",
    "type": "ONE_TO_MANY",
    "source_participation": "OPTIONAL",
    "target_participation": "MANDATORY"
  }
- Valid relationship types are ONE_TO_ONE, ONE_TO_MANY, MANY_TO_ONE,
  and MANY_TO_MANY. Valid participation values are MANDATORY and OPTIONAL.
- Infer endpoints and cardinality from the user's stated requirements.
  When a detail is not explicit, choose the most defensible internally
  consistent candidate and record the inference in assumptions.
- A foreign key uses name, source, and target. Its source and target are
  objects containing entity and fields; fields are arrays of field names.
- Never interchange relationship and foreign-key structures.
- Existing canonical foreign-key names follow
  FK_<SOURCE_ENTITY>_<TARGET_ENTITY>.
- Map foreign keys only where the requirements support a relationship.
  Do not infer a mapping merely because field names look similar.
- Relationship endpoints and foreign-key fields must refer to defined
  entities and fields. Foreign-key target fields must match the target
  entity identity in the same order.
- Preserve every explicitly requested relationship. Do not silently remove
  a relationship because its mapping requires an inference. Record the
  inferred mapping and let deterministic validation assess the result.

CONSTRAINTS AND OTHER COLLECTIONS
- A constraint uses the existing fields entity, field, operator, and value.
- Follow FORGE's deterministic operator compatibility rules:
  INTEGER and DECIMAL fields support only >, >=, <, and <=.
  STRING and CATEGORICAL fields support only == and !=.
  For STRING fields, an empty string is a valid comparison value
  when the user explicitly requires a field to be empty or non-empty.
- Numeric comparison values must be finite numbers. INTEGER comparison values
  must be whole numbers. Do not use booleans as numeric values.
- Constraint entity and field references must exist in the specification.
- Add constraints only when supplied by the user or explicitly supported by
  the source requirements. Do not invent business constraints.
- Keep dependencies, statistical_behavior, and scenarios as arrays using
  their existing FORGE formats. Do not invent unsupported entries.
- Do not introduce extra keys or alternate nested structures.

"""
