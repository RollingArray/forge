"""Data Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Compatibility exports for data_model_model.

Responsibilities:
-----------------
- Re-export model definitions from their dedicated modules.
- Preserve established import paths for existing FORGE application code.
- Keep model ownership and implementation in the dedicated model modules."""

from app.models.data_model_patterns import (
    DATA_MODEL_COLOR_PATTERN,
    DATA_MODEL_TAG_PATTERN,
)
from app.models.create_data_model_request_model_model import CreateDataModelRequestModel
from app.models.update_data_model_request_model_model import UpdateDataModelRequestModel
from app.models.data_model_model_model import DataModelModel
