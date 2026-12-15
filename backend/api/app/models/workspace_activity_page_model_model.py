"""workspace_activity_page_model_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
API model representing a paginated workspace activity response.

Responsibilities:
-----------------
- Return a collection of workspace activity entries.
- Expose the current offset and page limit.
- Indicate whether additional activity entries are available."""

from pydantic import BaseModel
from app.models.workspace_activity_model_model import WorkspaceActivityModel


class WorkspaceActivityPageModel(BaseModel):
    """Paginated API representation of Workspace activity."""

    activities: list[WorkspaceActivityModel]
    offset: int
    limit: int
    has_more: bool
