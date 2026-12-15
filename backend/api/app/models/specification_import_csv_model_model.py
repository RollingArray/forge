"""specification_import_csv_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Model for the CSV content used by the Specification Wizard.

Responsibilities:
-----------------
- Represent CSV content for entities and fields.
- Represent foreign keys, relationships, and constraints.
- Provide a validated payload shared by import workflows."""

from pydantic import BaseModel, ConfigDict


class SpecificationImportCsvModel(BaseModel):
    """CSV text supplied for each Specification Wizard section."""

    model_config = ConfigDict(extra="forbid")

    entities: str = ""
    fields_and_keys: str = ""
    foreign_keys: str = ""
    relationships: str = ""
    constraints: str = ""
