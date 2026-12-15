"""specification_import_preview_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Response model for an incremental specification import preview.

Responsibilities:
-----------------
- Report revision and CSV digest information.
- Summarize proposed additions and existing entries.
- Expose conflicts, issues, and section-level preview details."""

from typing import Any
from pydantic import BaseModel, ConfigDict


class SpecificationImportPreviewResponse(BaseModel):
    """Structured preview of additions and import findings."""

    model_config = ConfigDict(extra="forbid")

    base_revision: str
    csv_digest: str
    can_apply: bool
    summary: dict[str, int]
    sections: dict[str, dict[str, Any]]
    additions: list[dict[str, Any]]
    already_present: list[dict[str, Any]]
    conflicts: list[dict[str, Any]]
    issues: list[dict[str, Any]]
