"""Advanced Pattern Generation Engine

Author:
-------
Ranjoy Sen

Purpose:
--------
Parses, validates and evaluates FORGE Advanced Pattern Generation expressions.

Responsibilities:
-----------------
- Parse pattern expressions into a structured syntax tree.
- Validate pattern syntax and report unsupported expressions.
- Compile and cache reusable pattern representations.
- Evaluate parsed expressions to generate deterministic pattern values."""

from __future__ import annotations

import random

from app.services.shared.patterns.parser import (
    TOKENS,
    Node,
    PatternSyntaxError,
    _compile_pattern,
    validate_pattern,
)


MAX_OUTPUT_LENGTH = 4096











class PatternEngine:
    """Compile, validate and generate values from APG expressions."""

    @staticmethod
    def validate(pattern: str) -> list[str]:
        return validate_pattern(pattern)

    @staticmethod
    def generate(pattern: str, random_source: random.Random) -> str:
        tree = _compile_pattern(pattern)
        result = PatternEngine._evaluate(tree, random_source)

        if len(result) > MAX_OUTPUT_LENGTH:
            raise PatternSyntaxError(
                f"Generated pattern exceeds {MAX_OUTPUT_LENGTH} characters."
            )

        return result

    @staticmethod
    def _evaluate(node: Node, rng: random.Random) -> str:
        if node.kind == "literal":
            return node.value

        if node.kind == "token":
            return rng.choice(TOKENS[node.value])

        if node.kind == "numeric_range":
            minimum, maximum, width = node.value
            value = str(rng.randint(minimum, maximum))
            return value.zfill(width) if width else value

        if node.kind == "character_range":
            start, finish = node.value
            return chr(rng.randint(ord(start), ord(finish)))

        if node.kind == "sequence":
            parts = []
            total_length = 0

            for child in node.children:
                part = PatternEngine._evaluate(child, rng)
                total_length += len(part)

                if total_length > MAX_OUTPUT_LENGTH:
                    raise PatternSyntaxError(
                        f"Generated pattern exceeds {MAX_OUTPUT_LENGTH} characters."
                    )

                parts.append(part)

            return "".join(parts)

        if node.kind == "choice":
            selected = rng.choice(node.children)
            return PatternEngine._evaluate(selected, rng)

        if node.kind == "repeat":
            minimum, maximum = node.value
            count = rng.randint(minimum, maximum)
            child = node.children[0]

            parts = []
            total_length = 0

            for _ in range(count):
                part = PatternEngine._evaluate(child, rng)
                total_length += len(part)

                if total_length > MAX_OUTPUT_LENGTH:
                    raise PatternSyntaxError(
                        f"Generated pattern exceeds {MAX_OUTPUT_LENGTH} characters."
                    )

                parts.append(part)

            return "".join(parts)

        raise PatternSyntaxError(f"Unsupported pattern node: {node.kind}.")
