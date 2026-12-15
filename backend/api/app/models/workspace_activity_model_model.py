"""workspace_activity_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
API model representing a single workspace activity entry.

Responsibilities:
-----------------
- Represent the activity action and description.
- Expose the associated data model, actor, and target.
- Provide display metadata including time, icon, and accent."""

from pydantic import BaseModel


class WorkspaceActivityModel(BaseModel):
    """API representation of Workspace activity."""

    action: str
    description: str
    data_model: str
    actor: str
    target: str | None
    time: str
    icon: str
    accent: str
