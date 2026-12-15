"""Data Model Access Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Compatibility exports for data_model_access_model.

Responsibilities:
-----------------
- Re-export model definitions from their dedicated modules.
- Preserve established import paths for existing FORGE application code.
- Keep model ownership and implementation in the dedicated model modules."""

from app.models.grant_data_model_access_request_model_model import GrantDataModelAccessRequestModel
from app.models.update_data_model_access_request_model_model import UpdateDataModelAccessRequestModel
from app.models.data_model_access_model_model import DataModelAccessModel
