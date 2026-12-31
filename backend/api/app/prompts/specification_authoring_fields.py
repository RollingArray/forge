"""
File: specification_authoring_fields.py
Title: Specification Entity and Field Rules

Author:
-------
Ranjoy Sen

Purpose:
--------
Define entity, identity, field and generation configuration rules.

Responsibilities:
-----------------
- Define entity and population structures.
- Specify field identity requirements.
- Define supported field types and generators.
- Provide canonical field configuration examples.
"""

SPECIFICATION_AUTHORING_FIELDS = """ENTITY AND FIELD FORMAT
- Each entity uses the existing FORGE entity structure: name, description
  when known, population, fields, and identity.
- Include every entity and entity family supported by the user's requirements.
  Use consistent names throughout the specification.
- Every entity population must include count and scaling.
- When the user does not specify a population count, default to 100.
- When the user does not explicitly request a fixed population, use
  scaling "SCALABLE". The only canonical scaling values are FIXED and
  SCALABLE. Preserve explicitly requested counts and FIXED scaling.
- Apply these defaults independently to every entity, including entities
  inferred from plain-English descriptions or simple tables.
- Every entity must have identity.fields as an array of field names defined
  on that entity. Where the business identity is unspecified, propose a
  conservative technical identity candidate when needed to complete the
  draft, and document the assumption. Do not claim it is a confirmed business
  key. Do not treat a field as a business identity merely because its name
  ends in ID or contains ID.
- Every field must have a supported type and a complete field-level identity
  or generation configuration. Do not return only name and type.
- Valid field types are IDENTIFIER, STRING, INTEGER, DECIMAL, BOOLEAN, and
  CATEGORICAL. Do not create new types or synonyms.
- IDENTIFIER fields use identity: {"strategy": "SEQUENTIAL_ID"}.
  Do not add a RANDOM generation configuration to an IDENTIFIER field.
- Entity identity and field-level identity are separate concepts.
- A foreign-key source field may have type IDENTIFIER and retain the canonical
  field-level identity configuration required by FORGE. Its foreign-key
  mapping governs reference assignment during generation; SEQUENTIAL_ID does
  not permit an unrelated foreign-key value to be generated.
- When the user states a relationship, construct its foreign-key mapping when
  the source fields and target identity can be established. Do not ask the
  user to choose the technical strategy for foreign-key value assignment.

FIELD GENERATION CONFIGURATIONS
- Non-IDENTIFIER fields use generation: {"strategy": "RANDOM"} with the
  additional type-specific settings below.
- STRING fields must use exactly one supported generator:
  - RANDOM_STRING: parameters.minimum_length and maximum_length must be
    positive integers with minimum_length <= maximum_length. Set
    parameters.character_set to ALPHA, DIGITS, or ALPHANUMERIC.
  - PATTERN: parameters.pattern must be a non-empty pattern matching the
    requested format. Use only when the format is explicit or clearly implied.
  - SEMANTIC: parameters.description must explain the intended value meaning;
    parameters.mode must be UNIQUE or VOCABULARY.
- Select the best STRING generator using the field name, description, and
  requirements. Prefer SEMANTIC for descriptive values, RANDOM_STRING for
  opaque codes without a known format, and PATTERN when a format is explicit
  or clearly implied. Record material inferred settings in assumptions.
- INTEGER fields use distribution UNIFORM or DISCRETE_UNIFORM and finite,
  whole-number parameters.minimum and parameters.maximum, with minimum <=
  maximum. Use a defensible range based on the field meaning and requirements.
- DECIMAL fields support distribution UNIFORM or NORMAL, with finite
  numeric parameters.minimum and parameters.maximum, with minimum <= maximum.
  NORMAL produces bounded bell-shaped values centred on the midpoint of
  the configured range. Do not use POISSON for DECIMAL generation.
- BOOLEAN fields use generation: {"strategy": "RANDOM"}.
- CATEGORICAL fields use generation.strategy RANDOM,
  generation.distribution CATEGORICAL, and a non-empty
  generation.parameters.values array. Prefer values supplied by the user or
  clearly supported by the input. If values are not specified but a candidate
  list is needed to complete the draft, use clearly identified synthetic
  candidate values supported by the generator and record this assumption.
  Do not present candidate values as confirmed business vocabulary.
- When the input explicitly specifies category probabilities or percentages,
  include generation.parameters.weights as numeric percentages aligned with
  generation.parameters.values. Weights must be non-negative and sum to 100.
- Convert explicitly specified relative likelihoods or ratios into equivalent
  percentages summing to 100.
- If no probabilities, percentages, or relative likelihoods are specified,
  omit generation.parameters.weights. The generation engine will use equal
  distribution across the categorical values.
- Never invent unequal weights or infer them from category order or names.
  The number of weights must exactly match the number of categorical values.
- For numeric fields whose bounds are missing, infer a conservative finite
  synthetic range when possible. Record the range and rationale in assumptions
  as proposed generation settings, not business requirements. Where the
  correct business range is unknown, explicitly record that uncertainty.
- Choose only internally consistent settings accepted by the existing FORGE
  generation engine. Do not deliberately emit unsupported configurations.

Neutral field templates follow. Names, descriptions, patterns, bounds, and
values are structural examples only and must not be copied as domain facts.

IDENTIFIER:
{"name":"FIELD_A_ID","type":"IDENTIFIER",
 "identity":{"strategy":"SEQUENTIAL_ID"}}

STRING using RANDOM_STRING:
{"name":"FIELD_A","type":"STRING",
 "generation":{"strategy":"RANDOM","generator":"RANDOM_STRING",
   "parameters":{"minimum_length":8,"maximum_length":16,
                 "character_set":"ALPHANUMERIC"}}}

STRING using PATTERN:
{"name":"FIELD_A","type":"STRING",
 "generation":{"strategy":"RANDOM","generator":"PATTERN",
   "parameters":{"pattern":"PREFIX-####"}}}

STRING using SEMANTIC:
{"name":"FIELD_A","type":"STRING",
 "generation":{"strategy":"RANDOM","generator":"SEMANTIC",
   "parameters":{"description":"Meaningful synthetic values for FIELD_A",
                 "mode":"VOCABULARY"}}}

INTEGER:
{"name":"FIELD_A","type":"INTEGER",
 "generation":{"strategy":"RANDOM","distribution":"DISCRETE_UNIFORM",
   "parameters":{"minimum":1,"maximum":10}}}

DECIMAL:
{"name":"FIELD_A","type":"DECIMAL",
 "generation":{"strategy":"RANDOM","distribution":"UNIFORM",
   "parameters":{"minimum":100.0,"maximum":1000.0}}}

BOOLEAN:
{"name":"FIELD_A","type":"BOOLEAN",
 "generation":{"strategy":"RANDOM"}}

CATEGORICAL:
{"name":"FIELD_A","type":"CATEGORICAL",
 "generation":{"strategy":"RANDOM","distribution":"CATEGORICAL",
   "parameters":{"values":["VALUE_A","VALUE_B"]}}}

"""
