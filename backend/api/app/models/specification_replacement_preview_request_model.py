"""specification_replacement_preview_request_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Request model for previewing a complete specification replacement.

Responsibilities:
-----------------
- Accept the five-section specification CSV payload.
- Reuse the shared specification import CSV model.
- Define the input contract for replacement preview operations."""

from pydantic import BaseModel, ConfigDict
from app.models.specification_import_csv_model_model import SpecificationImportCsvModel


class SpecificationReplacementPreviewRequest(BaseModel):
    """Request to preview a complete five-section specification replacement."""

    model_config = ConfigDict(extra="forbid")

    csv: SpecificationImportCsvModel
