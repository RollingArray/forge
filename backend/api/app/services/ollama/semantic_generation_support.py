"""
semantic_generation_support.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides focused support operations for Ollama semantic generation.

Responsibilities:
------------------
- Validate semantic generation inputs.
- Construct Ollama semantic generation requests.
- Execute and validate Ollama responses.
- Collect unique values and calculate adaptive batch sizes.
"""

import json
from urllib.error import URLError

from app.constants.specification_vocabulary import (
    SEMANTIC_MODES,
    SEMANTIC_MODE_UNIQUE,
    SEMANTIC_MODE_VOCABULARY,
)
from app.prompts.semantic_prompt import SEMANTIC_GENERATION_SYSTEM_PROMPT


def prepare_semantic_generation(
    description,
    mode,
    count,
    exclude_values,
    attempt_limit,
    request_size,
):
    """Validate and normalize semantic generation inputs."""

    normalized_description = description.strip()
    normalized_mode = mode.strip().upper()

    if not normalized_description:
        raise ValueError(
            "Semantic generation requires a description.",
        )

    if normalized_mode not in SEMANTIC_MODES:
        raise ValueError(
            "Semantic generation mode must be UNIQUE or VOCABULARY.",
        )

    if count <= 0:
        raise ValueError(
            "Semantic generation count must be greater than zero.",
        )

    excluded_values = [
        value.strip()
        for value in (exclude_values or [])
        if isinstance(value, str) and value.strip()
    ]

    semantic_request_batch_size = 30
    maximum_adaptive_batch_size = 120

    if request_size is not None:
        if (
            isinstance(request_size, bool)
            or not isinstance(request_size, int)
            or request_size <= 0
        ):
            raise ValueError(
                "Semantic request size must be a positive integer."
            )

        next_request_size = min(
            maximum_adaptive_batch_size,
            request_size,
        )
    else:
        next_request_size = semantic_request_batch_size

    minimum_attempts = (
        count + semantic_request_batch_size - 1
    ) // semantic_request_batch_size
    max_attempts = minimum_attempts + 5

    if attempt_limit is not None:
        if (
            isinstance(attempt_limit, bool)
            or not isinstance(attempt_limit, int)
            or attempt_limit <= 0
        ):
            raise ValueError(
                "Semantic generation attempt limit must be a "
                "positive integer."
            )

        max_attempts = min(max_attempts, attempt_limit)

    return (
        normalized_description,
        normalized_mode,
        excluded_values,
        next_request_size,
        max_attempts,
        semantic_request_batch_size,
        maximum_adaptive_batch_size,
    )


def build_semantic_generation_payload(
    model,
    thinking_level,
    keep_alive,
    temperature,
    top_p,
    top_k,
    normalized_mode,
    description,
    requested_count,
    excluded_values,
    collected_values,
):
    """Build the structured Ollama semantic generation request."""

    request_payload = {
        "model": model,
        "think": thinking_level,
        "keep_alive": keep_alive,
        "messages": [
            {
                "role": "system",
                "content": SEMANTIC_GENERATION_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": (
                    f"Mode: {normalized_mode}\n"
                    f"Count: {requested_count}\n"
                    f"Description: {description}"
                    + (
                        "\nPreviously generated values (do not repeat):\n"
                        + json.dumps(
                            [
                                *excluded_values,
                                *collected_values,
                            ],
                            ensure_ascii=False,
                        )
                        if excluded_values or collected_values
                        else ""
                    )
                ),
            },
        ],
        "stream": False,
        "format": {
            "type": "object",
            "properties": {
                "values": {
                    "type": "array",
                    "items": {
                        "type": "string",
                    },
                },
            },
            "required": ["values"],
        },
    }

    options = {}
    if temperature is not None:
        options["temperature"] = temperature
    if top_p is not None:
        options["top_p"] = top_p
    if top_k is not None:
        options["top_k"] = top_k
    if options:
        request_payload["options"] = options

    return request_payload


def request_semantic_values(
    base_url,
    timeout,
    request_payload,
    request_factory,
    urlopen_func,
    timer,
):
    """Execute an Ollama request and validate its semantic values."""

    request = request_factory(
        f"{base_url}/api/chat",
        data=json.dumps(request_payload).encode("utf-8"),
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        ollama_started_at = timer()

        with urlopen_func(
            request,
            timeout=timeout,
        ) as response:
            payload = json.loads(
                response.read().decode("utf-8"),
            )

        ollama_elapsed_seconds = timer() - ollama_started_at
    except (OSError, URLError) as exc:
        raise RuntimeError(
            "FORGE AI could not reach the configured Ollama provider.",
        ) from exc

    message = payload.get("message")

    if not isinstance(message, dict):
        raise RuntimeError(
            "FORGE AI returned an invalid chat response.",
        )

    raw_response = message.get("content")

    if not isinstance(raw_response, str) or not raw_response.strip():
        raise RuntimeError(
            "FORGE AI returned an empty semantic generation response.",
        )

    try:
        result = json.loads(raw_response)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "FORGE AI returned invalid semantic generation JSON. "
            f"JSON error: {exc}. "
            f"Raw response: {raw_response!r}"
        ) from exc

    if not isinstance(result, dict):
        raise RuntimeError(
            "FORGE AI returned an invalid semantic generation structure.",
        )

    values = result.get("values")

    if not isinstance(values, list):
        raise RuntimeError(
            "FORGE AI semantic generation did not return a values list.",
        )

    if not all(
        isinstance(value, str) and value.strip()
        for value in values
    ):
        raise RuntimeError(
            "FORGE AI semantic generation returned invalid STRING values.",
        )

    return values, ollama_elapsed_seconds


def accept_semantic_values(
    values,
    collected_values,
    collected_set,
    count,
):
    """Accept new case-insensitive unique values."""

    unique_before = len(collected_values)
    duplicate_count = 0

    for value in values:
        normalized_value = value.strip()
        comparison_value = normalized_value.casefold()

        if comparison_value not in collected_set:
            collected_set.add(comparison_value)
            collected_values.append(normalized_value)

            if len(collected_values) == count:
                break
        else:
            duplicate_count += 1

    newly_accepted = len(collected_values) - unique_before

    return duplicate_count, newly_accepted


def calculate_next_semantic_batch_size(
    normalized_mode,
    count,
    effective_yield,
    semantic_request_batch_size,
    maximum_adaptive_batch_size,
    adaptive_generation_threshold,
):
    """Calculate the next request size using observed generation yield."""

    if (
        normalized_mode == SEMANTIC_MODE_UNIQUE
        and count >= adaptive_generation_threshold
        and effective_yield < 0.85
    ):
        bounded_yield = max(effective_yield, 0.25)
        adaptive_batch_size = int(
            semantic_request_batch_size / bounded_yield
            + 0.999999
        )
        return min(
            maximum_adaptive_batch_size,
            max(
                semantic_request_batch_size,
                adaptive_batch_size,
            ),
        )

    return semantic_request_batch_size
