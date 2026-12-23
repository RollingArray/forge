"""
File: workspace_template_model.py
Title: Workspace Template Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Represent a workspace template available in FORGE.

Responsibilities:
-----------------
- Expose the template name and description.
- Provide the template icon identifier.
- Expose the template accent metadata.
"""

from pydantic import BaseModel


class WorkspaceTemplateModel(BaseModel):
    name: str
    description: str
    icon: str
    accent: str
