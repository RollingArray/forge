"""FORGE AI provider interfaces and proposal data contracts.

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the abstract AI provider contract and immutable data structures
used to exchange AI-generated proposals and provider status information.

Responsibilities:
-----------------
- Define the AI provider availability and status representation.
- Model entity, field, relationship, and constraint proposals.
- Represent data model and whole-specification proposals.
- Define prompt refinement and semantic preview response structures.
- Establish the abstract contract implemented by AI providers.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Callable



@dataclass(frozen=True)
class AIProviderStatus:
    """Describes the current availability of an AI provider."""

    available: bool
    provider: str
    mode: str
    model: str | None
    message: str


@dataclass(frozen=True)
class AIEntityProposal:
    """Represents an AI-generated proposal for a FORGE entity."""

    name: str
    description: str
    population: int
    reasoning: str


@dataclass(frozen=True)
class AIDataModelProposal:
    """Represents an AI-generated proposal for a FORGE Data Model."""

    name: str
    description: str
    suggested_tags: list[str]
    reasoning: str


@dataclass(frozen=True)
class AIPromptRefinementQuestion:
    """Represents a targeted, typed question raised during prompt refinement."""

    id: str
    question: str
    answer_type: str
    options: list[str]
    suggested_answer: str | None
    recommendation_rationale: str | None
    required: bool


@dataclass(frozen=True)
class AIPromptRefinement:
    """Represents a refined business prompt ready for user review."""

    refined_prompt: str
    completeness_status: str
    summary: str
    understood_requirements: list[str]
    assumptions: list[str]
    open_questions: list[AIPromptRefinementQuestion]
    missing_requirements: list[str]


@dataclass(frozen=True)
class AIWholeSpecificationProposal:
    """Represents a proposed canonical specification for user review."""

    status: str
    message: str
    specification: dict[str, object] | None
    assumptions: list[str]
    clarification_questions: list[str]
    reasoning: str
    recommendations: list[dict[str, object]] = field(default_factory=list)
    decision_items: list[dict[str, object]] = field(default_factory=list)


@dataclass(frozen=True)
class AISemanticPreview:
    """Represents an AI-generated semantic field preview."""

    status: str
    message: str
    preview_values: list[str]


@dataclass(frozen=True)
class AIIdentityProposal:
    status: str
    message: str
    proposal: dict[str, object] | None


@dataclass(frozen=True)
class AIFieldProposal:
    """Represents an AI-generated FORGE field proposal."""

    status: str
    message: str
    proposal: dict[str, object] | None


@dataclass(frozen=True)
class AIRelationshipProposal:
    """Represents an AI-generated FORGE relationship proposal."""

    status: str
    message: str
    proposal: dict[str, object] | None


@dataclass(frozen=True)
class AIForeignKeyProposal:
    """Represents an AI-generated FORGE foreign key proposal."""

    status: str
    message: str
    proposal: dict[str, object] | None


@dataclass(frozen=True)
class AIConstraintProposal:
    """Represents an AI-generated FORGE constraint proposal."""

    status: str
    message: str
    proposal: dict[str, object] | None


class AIProvider(ABC):
    """Contract implemented by FORGE AI/LLM providers."""

    @abstractmethod
    def get_status(self) -> AIProviderStatus:
        """Return the current provider availability status."""
        raise NotImplementedError

    @abstractmethod
    def propose_entity(self, prompt: str) -> AIEntityProposal:
        """Generate a structured entity proposal without persistence."""
        raise NotImplementedError

    @abstractmethod
    def suggest_data_model(
        self,
        prompt: str,
    ) -> AIDataModelProposal:
        """Generate a structured Data Model proposal from user intent."""
        raise NotImplementedError

    @abstractmethod
    def refine_specification_prompt(
        self,
        prompt: str,
    ) -> AIPromptRefinement:
        """Refine an informal business description before specification authoring."""
        raise NotImplementedError

    @abstractmethod
    def propose_whole_specification(
        self,
        prompt: str,
        canonical_version: str,
        vocabulary_version: str,
    ) -> AIWholeSpecificationProposal:
        """Propose a complete canonical specification without persisting it."""
        raise NotImplementedError

    @abstractmethod
    def preview_semantic_values(
        self,
        description: str,
    ) -> AISemanticPreview:
        """Generate representative semantic field values for preview."""
        raise NotImplementedError

    @abstractmethod
    def generate_semantic_values_once(
        self,
        description: str,
        mode: str,
        count: int,
        exclude_values: list[str] | None = None,
        on_call_completed: Callable[[int, int, float, bool], None] | None = None,
        on_progress: Callable[[dict[str, int | float | bool | str]], None] | None = None,
    ) -> list[str]:
        """Execute exactly one semantic-generation provider call."""
        raise NotImplementedError

    @abstractmethod
    def generate_semantic_values(
        self,
        description: str,
        mode: str,
        count: int,
        exclude_values: list[str] | None = None,
        on_call_completed: Callable[[int, int, float, bool], None] | None = None,
        on_progress: Callable[[dict[str, int | float | bool | str]], None] | None = None,
        attempt_limit: int | None = None,
    ) -> list[str]:
        """Generate semantic STRING values for production data generation."""
        raise NotImplementedError

    @abstractmethod
    def propose_identity(
        self,
        mode: str,
        entity_name: str,
        fields: list[dict[str, object]],
        request: str,
        existing_identity: dict[str, object] | None = None,
    ) -> AIIdentityProposal:
        """Generate a structured FORGE entity identity proposal."""
        raise NotImplementedError

    @abstractmethod
    def propose_field(
        self,
        mode: str,
        entity_name: str,
        request: str,
        existing_field: dict[str, object] | None = None,
    ) -> AIFieldProposal:
        """Generate a structured FORGE field proposal."""
        raise NotImplementedError
    @abstractmethod
    def propose_relationship(
        self,
        mode: str,
        entities: list[dict[str, object]],
        request: str,
        existing_relationship: dict[str, object] | None = None,
    ) -> AIRelationshipProposal:
        """Generate a structured FORGE relationship proposal."""
        raise NotImplementedError

    @abstractmethod
    def propose_foreign_key(
        self,
        mode: str,
        entities: list[dict[str, object]],
        request: str,
        existing_foreign_key: dict[str, object] | None = None,
    ) -> AIForeignKeyProposal:
        """Generate a structured FORGE foreign key proposal."""
        raise NotImplementedError

    @abstractmethod
    def propose_constraint(
        self,
        mode: str,
        entities: list[dict[str, object]],
        request: str,
        existing_constraint: dict[str, object] | None = None,
    ) -> AIConstraintProposal:
        """Generate a structured FORGE constraint proposal."""
        raise NotImplementedError


