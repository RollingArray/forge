"""
File: Advanced Pattern Parser

Advanced Pattern Parser

Author:
-------
Ranjoy Sen

Purpose:
--------
Parse and validate FORGE Advanced Pattern Generation expressions independently of value generation.

Responsibilities:
-----------------
- Define the supported pattern grammar and syntax limits.
- Parse expressions into immutable syntax-tree nodes.
- Validate pattern syntax and report precise errors.
- Cache compiled pattern representations.
"""

from __future__ import annotations

import re
from functools import lru_cache
from dataclasses import dataclass
from typing import Any


MAX_PATTERN_LENGTH = 512



MAX_NESTING_DEPTH = 8



MAX_REPETITION = 256



TOKENS = {
    "#": "0123456789",
    "A": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "a": "abcdefghijklmnopqrstuvwxyz",
    "X": (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "abcdefghijklmnopqrstuvwxyz"
        "0123456789"
    ),
}



class PatternSyntaxError(ValueError):
    """Raised when an APG pattern is malformed or unsupported."""



@dataclass(frozen=True)
class Node:
    kind: str
    value: Any = None
    children: tuple["Node", ...] = ()



class PatternParser:
    def __init__(self, pattern: str) -> None:
        if not isinstance(pattern, str) or not pattern:
            raise PatternSyntaxError("Pattern must be a non-empty string.")

        if len(pattern) > MAX_PATTERN_LENGTH:
            raise PatternSyntaxError(
                f"Pattern exceeds the {MAX_PATTERN_LENGTH}-character limit."
            )

        self.pattern = pattern
        self.position = 0

    def parse(self) -> Node:
        node = self._sequence(0)

        if self._peek() == "|":
            raise self._error(
                "Alternatives must be enclosed in parentheses."
            )

        if self.position != len(self.pattern):
            raise self._error("Unexpected character.")

        return node

    def _expression(self, depth: int) -> Node:
        if depth > MAX_NESTING_DEPTH:
            raise self._error(
                f"Pattern nesting exceeds {MAX_NESTING_DEPTH} levels."
            )

        alternatives = [self._sequence(depth)]

        while self._peek() == "|":
            self.position += 1
            alternatives.append(self._sequence(depth))

        if len(alternatives) == 1:
            return alternatives[0]

        return Node("choice", children=tuple(alternatives))

    def _sequence(self, depth: int) -> Node:
        nodes = []

        while self.position < len(self.pattern):
            if self._peek() in {")", "|"}:
                break

            node = self._atom(depth)
            node = self._repetition(node)
            nodes.append(node)

        if not nodes:
            raise self._error("Empty expressions are not supported.")

        if len(nodes) == 1:
            return nodes[0]

        return Node("sequence", children=tuple(nodes))

    def _atom(self, depth: int) -> Node:
        character = self._peek()

        if character == "\\":
            self.position += 1
            if self.position >= len(self.pattern):
                raise self._error("Escape character must be followed by a character.")

            literal = self.pattern[self.position]
            self.position += 1
            return Node("literal", literal)

        if character in TOKENS:
            self.position += 1
            return Node("token", character)

        if character == "(":
            self.position += 1
            node = self._expression(depth + 1)

            if self._peek() != ")":
                raise self._error("Missing closing parenthesis.")

            self.position += 1
            return node

        if character == "{":
            return self._range()

        if character in {")", "|", "}"}:
            raise self._error("Unexpected delimiter.")

        self.position += 1
        return Node("literal", character)

    def _range(self) -> Node:
        end = self.pattern.find("}", self.position)

        if end == -1:
            raise self._error("Range is missing a closing brace.")

        content = self.pattern[self.position + 1:end]
        self.position = end + 1

        numeric = re.fullmatch(r"(\d+)\.\.(\d+)", content)

        if numeric:
            start, finish = numeric.groups()

            if int(start) > int(finish):
                raise self._error("Range minimum cannot exceed maximum.")

            width = len(start) if len(start) == len(finish) else 0

            return Node(
                "numeric_range",
                (int(start), int(finish), width),
            )

        characters = re.fullmatch(r"([A-Za-z])\.\.([A-Za-z])", content)

        if characters:
            start, finish = characters.groups()

            if start.isupper() != finish.isupper():
                raise self._error(
                    "Character ranges must use the same letter case."
                )

            if ord(start) > ord(finish):
                raise self._error(
                    "Character range start cannot exceed its end."
                )

            return Node("character_range", (start, finish))

        raise self._error(f"Unsupported range expression: {{{content}}}.")

    def _repetition(self, node: Node) -> Node:
        if self._peek() != "{":
            return node

        end = self.pattern.find("}", self.position)

        if end == -1:
            raise self._error("Repetition is missing a closing brace.")

        content = self.pattern[self.position + 1:end]

        # A range is a separate expression, not a repetition suffix.
        if ".." in content:
            return node

        match = re.fullmatch(r"(\d+)(?:,(\d+))?", content)

        if not match:
            raise self._error(
                f"Invalid repetition expression: {{{content}}}."
            )

        minimum = int(match.group(1))
        maximum = int(match.group(2) or match.group(1))

        if minimum < 1 or maximum < minimum:
            raise self._error("Repetition requires positive ordered counts.")

        if maximum > MAX_REPETITION:
            raise self._error(
                f"Repetition cannot exceed {MAX_REPETITION}."
            )

        self.position = end + 1
        return Node("repeat", (minimum, maximum), (node,))

    def _peek(self) -> str | None:
        if self.position >= len(self.pattern):
            return None
        return self.pattern[self.position]

    def _error(self, message: str) -> PatternSyntaxError:
        return PatternSyntaxError(
            f"{message} Position: {self.position + 1}."
        )



@lru_cache(maxsize=512)
def _compile_pattern(pattern: str) -> Node:
    """Compile a pattern once and reuse its immutable syntax tree."""
    return PatternParser(pattern).parse()




def validate_pattern(pattern: str) -> list[str]:
    """Return syntax errors for an APG pattern expression."""
    try:
        _compile_pattern(pattern)
    except PatternSyntaxError as exc:
        return [str(exc)]
    return []
