"""specification_replacement_apply_request_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Request model for applying a reviewed specification replacement.

Responsibilities:
-----------------
- Validate the base specification revision.
- Validate the digest of the reviewed CSV content.
- Carry the complete replacement CSV payload."""

from pydantic import BaseModel, ConfigDict, Field
from app.models.specification_import_csv_model_model import SpecificationImportCsvModel


class SpecificationReplacementApplyRequest(BaseModel):
    """Apply the exact CSV content reviewed against a canonical revision."""

    model_config = ConfigDict(extra="forbid")

    base_revision: str = Field(
        min_length=64,
        max_length=64,
        pattern=r"^[a-f0-9]{64}$",
    )
    csv_digest: str = Field(
        min_length=64,
        max_length=64,
        pattern=r"^[a-f0-9]{64}$",
    )
    csv: SpecificationImportCsvModel
