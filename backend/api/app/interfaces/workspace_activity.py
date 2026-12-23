"""
File: workspace_activity.py
Title: Workspace Activity Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the presentation representation of workspace activity entries.

Responsibilities:
-----------------
- Represent the activity action and description.
- Identify the associated data model and actor.
- Capture optional activity targets and display time.
- Provide icon and accent presentation metadata.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkspaceActivity:
    """Define the presentation contract for Workspace activity."""

    action: str
    description: str
    data_model: str
    actor: str
    target: str | None
    time: str
    icon: str
    accent: str
