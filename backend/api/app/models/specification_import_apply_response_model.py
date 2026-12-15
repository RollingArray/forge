"""specification_import_apply_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Response model describing the result of a specification import.

Responsibilities:
-----------------
- Report whether the import was applied.
- Return import summary counts.
- Expose the resulting specification revision."""

from pydantic import BaseModel, ConfigDict


class SpecificationImportApplyResponse(BaseModel):
    """Result of applying a reviewed specification import."""

    model_config = ConfigDict(extra="forbid")

    applied: bool
    summary: dict[str, int]
    specification_revision: str
