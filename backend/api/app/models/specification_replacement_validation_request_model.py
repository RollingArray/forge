"""specification_replacement_validation_request_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Request model for validating a specification replacement candidate.

Responsibilities:
-----------------
- Validate the base specification revision.
- Validate the digest of the replacement CSV content.
- Carry the candidate CSV without requesting persistence."""

from pydantic import BaseModel, ConfigDict, Field
from app.models.specification_import_csv_model_model import SpecificationImportCsvModel


class SpecificationReplacementValidationRequest(BaseModel):
    """Validate the exact CSV replacement candidate without persisting it."""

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
