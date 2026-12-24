"""File: semantic_base.py

SemanticBaseMixin

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide semantic storage paths and class configuration.

Responsibilities:
-----------------
- Initialize the semantic persistence root.
- Define semantic schema and supported modes.
- Validate filesystem path components.
- Resolve safe semantic document paths.
"""

from __future__ import annotations

from app.constants.specification_vocabulary import SEMANTIC_MODES
from app.core.data_paths import DATA_MODEL_ROOT
from ._semantic_support import *

class SemanticBaseMixin:
    SCHEMA_VERSION = "2.0"
    SUPPORTED_MODES = SEMANTIC_MODES
    MAX_GLOBAL_ROW_INDEX = (1 << 63) - 1
    _WINDOWS_RESERVED = re.compile(
        r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?$",
        re.IGNORECASE,
    )

    def __init__(self) -> None:
        self._root = DATA_MODEL_ROOT

    @classmethod
    def _validate_path_component(cls, value: str, label: str) -> str:
        if not isinstance(value, str) or not value:
            raise ValueError(f"{label} must be a non-empty string.")

        if (
            value in {".", ".."}
            or any(char in value for char in ("/", "\\"))
            or any(ord(char) < 32 for char in value)
            or any(char in value for char in '<>:"|?*')
            or value.endswith((" ", "."))
            or cls._WINDOWS_RESERVED.fullmatch(value)
        ):
            raise ValueError(f"Invalid {label}: {value!r}.")

        return value

    def _semantic_path(self, data_model_id: str, job_id: str) -> Path:
        model_component = self._validate_path_component(
            data_model_id,
            "data_model_id",
        )
        job_component = self._validate_path_component(job_id, "job_id")

        root = self._root.resolve()
        path = (
            root
            / model_component
            / "generation"
            / job_component
            / "semantic.json"
        )

        resolved_path = path.resolve()
        try:
            resolved_path.relative_to(root)
        except ValueError as exc:
            raise ValueError(
                "Semantic path escapes the configured data-model root."
            ) from exc

        return path
