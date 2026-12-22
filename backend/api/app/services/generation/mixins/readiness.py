"""Generation Readiness and Validation

Author:
-------
Ranjoy Sen

Purpose:
--------
Builds generation readiness information and validates specifications before execution.

Responsibilities:
-----------------
- Build the generation readiness response.
- Evaluate entity readiness information.
- Validate the generation specification.
- Report specification validation errors through the readiness contract."""

from app.models.generation_model import (
    GenerationEntityReadiness,
    GenerationReadinessResponse,
)
from app.services.specification.validation.errors import SpecificationValidationError


class GenerationServiceReadinessMixin:
    """Build and validate generation readiness contracts."""

    def get_readiness(
        self,
        data_model_id: str,
    ) -> GenerationReadinessResponse | None:
        """Build the generation readiness contract for a Data Model."""

        specification = self._specification_service.get_specification(
            data_model_id=data_model_id,
        )

        if specification is None:
            return None

        self._validate_specification(specification)

        plan = self._generation_planner.build(
            specification=specification,
        )

        entity_plans = {
            entity_plan.entity_name: entity_plan for entity_plan in plan.entities
        }

        entities = [
            GenerationEntityReadiness(
                entity_name=entity_name,
                target_rows=entity_plans[entity_name].target_rows,
                generation_order=index,
                dependencies=[
                    dependency.parent_entity
                    for dependency in entity_plans[entity_name].dependencies
                ],
            )
            for index, entity_name in enumerate(
                plan.generation_order,
                start=1,
            )
        ]

        return GenerationReadinessResponse(
            data_model_id=data_model_id,
            ready=bool(entities),
            entity_count=len(entities),
            total_target_rows=sum(entity.target_rows for entity in entities),
            generation_order=[entity.entity_name for entity in entities],
            entities=entities,
            generation=specification.get("generation", {}),
        )

    def _validate_specification(
        self,
        specification: dict,
    ) -> None:
        """Enforce canonical validation before generation."""
        result = self._specification_validation_service.validate(
            specification
        )
        if not result.get("can_continue", False):
            raise SpecificationValidationError(result)
