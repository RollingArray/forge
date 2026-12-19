"""FORGE AI Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Provides application-level AI capabilities through the configured AI provider.

Responsibilities:
-----------------
- Expose AI provider capabilities and availability information.
- Coordinate data-model, entity, field and relationship proposal operations.
- Support specification prompt refinement and whole-specification proposals.
- Generate and preview semantic values with progress and call estimates.
- Delegate semantic generation to its dedicated implementation module."""

from math import ceil
from app.services.ai_service_semantic_generation import generate_semantic_values as _generate_semantic_values
from typing import Callable

from app.constants.generation import (
    SEMANTIC_BATCH_SIZE,
    SEMANTIC_RETRY_OVERHEAD,
    SEMANTIC_MAX_STALLED_CALLS,
    SEMANTIC_YIELD_WINDOW,
    SEMANTIC_MAX_ADAPTIVE_BATCH_SIZE,
)

from app.interfaces.ai_provider import (
    AIPromptRefinement,
    AIDataModelProposal,
    AIWholeSpecificationProposal,
    AIEntityProposal,
    AIConstraintProposal,
    AIForeignKeyProposal,
    AIFieldProposal,
    AIIdentityProposal,
    AIRelationshipProposal,
    AISemanticPreview,
    AIProvider,
    AIProviderStatus,
)


class AIService:
    """Provides application-level AI capabilities."""

    def __init__(
        self,
        provider: AIProvider,
        *,
        semantic_batch_size: int = SEMANTIC_BATCH_SIZE,
        semantic_retry_overhead: int = SEMANTIC_RETRY_OVERHEAD,
        semantic_max_stalled_calls: int = SEMANTIC_MAX_STALLED_CALLS,
        semantic_yield_window: int = SEMANTIC_YIELD_WINDOW,
        semantic_max_adaptive_batch_size: int = SEMANTIC_MAX_ADAPTIVE_BATCH_SIZE,
    ) -> None:
        settings = {
            "semantic_batch_size": semantic_batch_size,
            "semantic_retry_overhead": semantic_retry_overhead,
            "semantic_max_stalled_calls": semantic_max_stalled_calls,
            "semantic_yield_window": semantic_yield_window,
            "semantic_max_adaptive_batch_size": semantic_max_adaptive_batch_size,
        }

        for name, value in settings.items():
            minimum = 0 if name == "semantic_retry_overhead" else 1

            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value < minimum
            ):
                requirement = (
                    "a non-negative integer"
                    if minimum == 0
                    else "a positive integer"
                )
                raise ValueError(f"{name} must be {requirement}.")

        if semantic_max_adaptive_batch_size < semantic_batch_size:
            raise ValueError(
                "semantic_max_adaptive_batch_size cannot be smaller "
                "than semantic_batch_size."
            )

        self._provider = provider
        self._semantic_batch_size = semantic_batch_size
        self._semantic_retry_overhead = semantic_retry_overhead
        self._semantic_max_stalled_calls = semantic_max_stalled_calls
        self._semantic_yield_window = semantic_yield_window
        self._semantic_max_adaptive_batch_size = (
            semantic_max_adaptive_batch_size
        )

    def get_capabilities(self) -> AIProviderStatus:
        """Return the current AI capability status."""

        return self._provider.get_status()

    def propose_entity(self, prompt: str) -> AIEntityProposal:
        """Generate an entity proposal without persisting it."""

        return self._provider.propose_entity(prompt)

    def refine_specification_prompt(
        self,
        prompt: str,
    ) -> AIPromptRefinement:
        """Refine a business description before specification authoring."""

        return self._provider.refine_specification_prompt(prompt=prompt)

    def propose_whole_specification(
        self,
        prompt: str,
        canonical_version: str,
        vocabulary_version: str,
    ) -> AIWholeSpecificationProposal:
        """Propose a canonical specification without persisting it."""

        return self._provider.propose_whole_specification(
            prompt=prompt,
            canonical_version=canonical_version,
            vocabulary_version=vocabulary_version,
        )

    def suggest_data_model(
        self,
        prompt: str,
    ) -> AIDataModelProposal:
        """Generate a Data Model proposal from user intent."""

        return self._provider.suggest_data_model(prompt)

    def generate_semantic_values(
        self,
        description: str,
        mode: str,
        count: int,
        exclude_values: list[str] | None = None,
        on_call_completed: Callable[[int, int, float, bool], None] | None = None,
        on_progress: Callable[[dict[str, int | float | bool | str]], None] | None = None,
        before_semantic_call: Callable[[], None] | None = None,
    ) -> list[str]:
        """Generate semantic values using continuous deficit reconciliation."""
        return _generate_semantic_values(
            self,
            description=description,
            mode=mode,
            count=count,
            exclude_values=exclude_values,
            on_call_completed=on_call_completed,
            on_progress=on_progress,
            before_semantic_call=before_semantic_call,
        )

    def _estimate_remaining_calls(
        self,
        remaining: int,
        observed_yields: list[int],
    ) -> int:
        """Forecast remaining calls from the rolling observed yield."""

        if remaining <= 0:
            return 0

        # Zero-yield calls are meaningful observations. Excluding them
        # would make the forecast unrealistically optimistic.
        if observed_yields:
            average_yield = sum(observed_yields) / len(observed_yields)

            if average_yield > 0:
                return (
                    ceil(remaining / average_yield)
                    + self._semantic_retry_overhead
                )

        return (
            ceil(remaining / self._semantic_batch_size)
            + self._semantic_retry_overhead
        )

    def preview_semantic_values(
        self,
        description: str,
    ) -> AISemanticPreview:
        """Generate representative semantic field values for preview."""

        return self._provider.preview_semantic_values(description)

    def propose_identity(
        self,
        mode: str,
        entity_name: str,
        fields: list[dict[str, object]],
        request: str,
        existing_identity: dict[str, object] | None = None,
    ) -> AIIdentityProposal:
        return self._provider.propose_identity(
            mode=mode,
            entity_name=entity_name,
            fields=fields,
            request=request,
            existing_identity=existing_identity,
        )

    def propose_relationship(
        self,
        mode: str,
        entities: list[dict[str, object]],
        request: str,
        existing_relationship: dict[str, object] | None = None,
    ) -> AIRelationshipProposal:
        """Generate a structured FORGE relationship proposal."""

        return self._provider.propose_relationship(
            mode=mode,
            entities=entities,
            request=request,
            existing_relationship=existing_relationship,
        )


    def propose_foreign_key(
        self,
        mode: str,
        entities: list[dict[str, object]],
        request: str,
        existing_foreign_key: dict[str, object] | None = None,
    ) -> AIForeignKeyProposal:
        """Generate a structured FORGE foreign key proposal."""

        return self._provider.propose_foreign_key(
            mode=mode,
            entities=entities,
            request=request,
            existing_foreign_key=existing_foreign_key,
        )

    def propose_constraint(
        self,
        mode: str,
        entities: list[dict[str, object]],
        request: str,
        existing_constraint: dict[str, object] | None = None,
    ) -> AIConstraintProposal:
        """Generate a structured FORGE constraint proposal."""

        return self._provider.propose_constraint(
            mode=mode,
            entities=entities,
            request=request,
            existing_constraint=existing_constraint,
        )

    def propose_field(
        self,
        mode: str,
        entity_name: str,
        request: str,
        existing_field: dict[str, object] | None = None,
    ) -> AIFieldProposal:
        """Generate a structured FORGE field proposal."""

        return self._provider.propose_field(
            mode=mode,
            entity_name=entity_name,
            request=request,
            existing_field=existing_field,
        )
