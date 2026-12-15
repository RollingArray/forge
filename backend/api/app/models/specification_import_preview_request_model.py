"""specification_import_preview_request_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Request model for previewing an incremental specification import.

Responsibilities:
-----------------
- Accept the CSV sections proposed for import.
- Reuse the shared specification import CSV model.
- Define the input contract for import preview operations."""

from pydantic import BaseModel, ConfigDict
from app.models.specification_import_csv_model_model import SpecificationImportCsvModel


class SpecificationImportPreviewRequest(BaseModel):
    """Request to preview an incremental specification import."""

    model_config = ConfigDict(extra="forbid")

    csv: SpecificationImportCsvModel
