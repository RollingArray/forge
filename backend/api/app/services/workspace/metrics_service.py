"""
File: metrics_service.py

metrics_service.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Calculate workspace-level data model and generation metrics.

Responsibilities:
-----------------
- Retrieve data models owned by a workspace user.
- Count entities from persisted specifications.
- Inspect completed generation jobs and their CSV artifacts.
- Calculate generated dataset and record totals.
"""

from app.core.data_paths import DATA_MODEL_ROOT
from app.interfaces.data_model_repository import DataModelRepository
from app.interfaces.workspace_metrics import WorkspaceMetrics
from app.models.generation_entity_status_model import (
    GenerationEntityStatus as EntityStatus,
)
from app.models.generation_job_status_model import (
    GenerationJobStatus as JobStatus,
)


class WorkspaceMetricsService:
    def __init__(self, data_model_repository: DataModelRepository) -> None:
        self._data_model_repository = data_model_repository

    def get_metrics(
        self,
        owner_user_id: str,
    ) -> WorkspaceMetrics:
        data_models = self._data_model_repository.get_by_owner_user_id(
            owner_user_id=owner_user_id,
        )

        import csv
        import json

        data_root = DATA_MODEL_ROOT
        total_entities = 0
        generated_datasets = 0
        total_records = 0

        for data_model in data_models:
            model_root = data_root / data_model.data_model_id
            specification_path = model_root / "specification.json"

            if specification_path.is_file():
                try:
                    specification = json.loads(
                        specification_path.read_text(encoding="utf-8")
                    )
                    entities = specification.get("entities", [])
                    if isinstance(entities, list):
                        total_entities += len(entities)
                except (OSError, json.JSONDecodeError):
                    pass

            generation_root = model_root / "generation"
            if not generation_root.is_dir():
                continue

            for job_path in generation_root.glob("*/job.json"):
                try:
                    job = json.loads(job_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue

                if job.get("status") != JobStatus.COMPLETED:
                    continue

                for entity in job.get("entities", []):
                    if not isinstance(entity, dict):
                        continue
                    if entity.get("status") != EntityStatus.COMPLETED:
                        continue

                    entity_name = entity.get("entity_name")
                    if not isinstance(entity_name, str) or not entity_name:
                        continue

                    csv_path = job_path.parent / "generated" / f"{entity_name}.csv"
                    if not csv_path.is_file():
                        continue

                    try:
                        with csv_path.open(
                            "r", encoding="utf-8-sig", newline=""
                        ) as csv_file:
                            row_count = sum(1 for _ in csv.reader(csv_file))
                        if row_count > 0:
                            generated_datasets += 1
                            total_records += row_count - 1
                    except (OSError, UnicodeError, csv.Error):
                        continue

        return WorkspaceMetrics(
            total_data_models=len(data_models),
            total_entities=total_entities,
            generated_datasets=generated_datasets,
            total_records=total_records,
        )
