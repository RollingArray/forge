"""
File: workspace_metrics.py
Title: Workspace Metrics Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define aggregate metrics displayed in the FORGE workspace.

Responsibilities:
-----------------
- Represent the total number of data models.
- Track aggregate entity counts.
- Represent generated dataset counts.
- Track total generated records.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkspaceMetrics:
    total_data_models: int
    total_entities: int
    generated_datasets: int
    total_records: int
