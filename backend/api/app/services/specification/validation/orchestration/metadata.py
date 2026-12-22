"""
Specification Metadata Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Validate specification, vocabulary, model and generation metadata.

Responsibilities:
-----------------
- Validate specification version information.
- Validate model definition and model name.
- Validate generation configuration and seed.
"""

def validate_specification_metadata(specification, add):
    raw_version = specification.get("version")
    version = raw_version.strip() if isinstance(raw_version, str) else ""

    if version:
        add(
            "passed",
            "Specification",
            "Specification version is defined",
            f"Version {version}.",
        )
    else:
        add(
            "error",
            "Specification",
            "Specification version is missing",
            "A specification version is required.",
        )

    raw_vocabulary_version = specification.get("vocabulary_version")
    vocabulary_version = (
        raw_vocabulary_version.strip()
        if isinstance(raw_vocabulary_version, str)
        else ""
    )

    if vocabulary_version:
        add(
            "passed",
            "Specification",
            "Vocabulary version is defined",
            f"Vocabulary version {vocabulary_version}.",
        )
    else:
        add(
            "error",
            "Specification",
            "Vocabulary version is missing",
            "A vocabulary version is required.",
        )

    model = specification.get("model")
    model_is_object = isinstance(model, dict)
    if not model_is_object:
        add(
            "error",
            "Model",
            "Invalid model definition",
            "The specification model value must be an object.",
        )
        model = {}

    model_name_value = model.get("name")
    model_name = (
        model_name_value.strip()
        if isinstance(model_name_value, str)
        else ""
    )
    if model_is_object and model_name:
        add(
            "passed",
            "Model",
            "Model definition is valid",
            f"Model '{model_name}' is defined.",
        )
    elif model_is_object:
        add(
            "error",
            "Model",
            "Model name is missing",
            "The specification must identify the model with a non-empty string.",
        )

    generation = specification.get("generation")
    generation_is_object = isinstance(generation, dict)
    if not generation_is_object:
        add(
            "error",
            "Generation",
            "Invalid generation definition",
            "The specification generation value must be an object.",
        )
        generation = {}
    seed = generation.get("seed")

    if generation_is_object and isinstance(seed, int) and not isinstance(seed, bool):
        add(
            "passed",
            "Generation",
            "Generation seed is valid",
            f"Seed {seed} is configured.",
        )
    elif generation_is_object:
        add(
            "error",
            "Generation",
            "Generation seed is invalid",
            "Generation seed must be an integer.",
        )
    return (model_name, version, vocabulary_version)
