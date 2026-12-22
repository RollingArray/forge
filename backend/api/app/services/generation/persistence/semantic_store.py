"""File: semantic_store.py

Generation Semantic Store

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide the public interface for durable semantic generation state.

Responsibilities:
-----------------
- Preserve the GenerationSemanticStore public API.
- Compose focused semantic persistence mixins.
- Expose semantic integrity exceptions.
- Maintain existing semantic persistence behavior.
"""

from __future__ import annotations

from ._semantic_support import SemanticStoreIntegrityError
from .semantic_base import SemanticBaseMixin
from .semantic_validation import SemanticValidationMixin
from .semantic_document import SemanticDocumentMixin
from .semantic_vocabulary import SemanticVocabularyMixin
from .semantic_uniqueness import SemanticUniquenessMixin


class GenerationSemanticStore(
    SemanticUniquenessMixin,
    SemanticVocabularyMixin,
    SemanticDocumentMixin,
    SemanticValidationMixin,
    SemanticBaseMixin,
):
    """Persist semantic values safely across generation interruptions."""
