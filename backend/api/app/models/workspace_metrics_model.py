"""
File: workspace_metrics_model.py
Title: Workspace Metrics Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Represent aggregate metrics displayed for a FORGE workspace.

Responsibilities:
-----------------
- Report the total number of data models.
- Report the total number of entities.
- Report the number of generated datasets.
- Report the total number of generated records.
"""

from pydantic import BaseModel


class WorkspaceMetricsModel(BaseModel):
    total_data_models: int
    total_entities: int
    generated_datasets: int
    total_records: int
