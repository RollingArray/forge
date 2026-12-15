"""Workspace Activity Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Compatibility facade for workspace_activity_model.py.

Responsibilities:
-----------------
- Re-export model definitions from their dedicated modules.
- Preserve established import paths for existing FORGE application code.
- Keep model ownership and implementation in the dedicated model modules."""

from app.models.workspace_activity_model_model import WorkspaceActivityModel
from app.models.workspace_activity_page_model_model import WorkspaceActivityPageModel
