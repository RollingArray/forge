"""
Shared specification API dependencies.

Author:
-------
Ranjoy Sen

Purpose:
--------
Organize FORGE specification API functionality.

Responsibilities:
-----------------
- Create shared service instances for specification endpoints.
- Provide common specification progression validation.
- Expose shared logging and workflow dependencies.
"""
import logging
from fastapi import HTTPException, status
from app.services.data_model.data_model_access_service import DataModelAccessService
from app.services.activity.activity_service import ActivityService
from app.repositories.json_data_model_repository import JsonDataModelRepository
from app.repositories.json_specification_repository import JsonSpecificationRepository
from app.services.population.service import PopulationService
from app.services.specification.core.service import SpecificationService
from app.services.specification.validation.service import SpecificationValidationService
from app.services.specification.imports.service import SpecificationImportService
from app.services.specification.csv.replacement.service import SpecificationCsvReplacementService
from app.services.specification.csv.export_service import SpecificationCsvExportService

logger = logging.getLogger(__name__)

population_service = PopulationService()

specification_service = SpecificationService()

specification_validation_service = SpecificationValidationService()

data_model_access_service = DataModelAccessService()

activity_service = ActivityService()

data_model_repository = JsonDataModelRepository()

specification_import_service = SpecificationImportService()

specification_csv_replacement_service = (
    SpecificationCsvReplacementService()
)

specification_csv_export_service = SpecificationCsvExportService()

specification_import_repository = JsonSpecificationRepository()

def _require_valid_specification_for_progression(
    data_model_id: str,
) -> dict:
    """Block population progression when canonical validation fails."""

    specification = specification_service.get_specification(
        data_model_id=data_model_id,
    )
    if specification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data model not found.",
        )

    result = specification_validation_service.validate(specification)
    if not result.get("can_continue", False):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=result,
        )

    return specification
