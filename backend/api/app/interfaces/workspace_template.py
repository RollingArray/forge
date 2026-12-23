"""
File: workspace_template.py
Title: Workspace Template Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the presentation metadata for workspace templates.

Responsibilities:
-----------------
- Represent the workspace template name and description.
- Provide the template icon.
- Provide the template accent presentation value.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkspaceTemplate:
    name: str
    description: str
    icon: str
    accent: str
