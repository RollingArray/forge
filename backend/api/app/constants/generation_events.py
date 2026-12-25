"""Generation SSE event vocabulary.

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the supported generation event transport vocabulary.

Responsibilities:
-----------------
- Define generation SSE event identities.
- Preserve stable event names exposed to API clients.
- Identify terminal events recognized by the SSE stream.
"""

from enum import StrEnum


class GenerationEventType(StrEnum):
    """Define supported generation SSE event identities."""

    JOB_SNAPSHOT = "JOB_SNAPSHOT"

    GENERATION_STARTED = "GENERATION_STARTED"
    GENERATION_ACTIVITY = "GENERATION_ACTIVITY"
    GENERATION_COMPLETED = "GENERATION_COMPLETED"
    GENERATION_FAILED = "GENERATION_FAILED"
    GENERATION_CANCELLED = "GENERATION_CANCELLED"
    GENERATION_PAUSED = "GENERATION_PAUSED"

    CHUNK_PROGRESS = "CHUNK_PROGRESS"
    CHUNK_COMMITTED = "CHUNK_COMMITTED"
    ENTITY_COMPLETED = "ENTITY_COMPLETED"

    SEMANTIC_CALL_PROGRESS = "SEMANTIC_CALL_PROGRESS"


# GENERATION_FAILED remains recognized for compatibility with older publishers.
TERMINAL_GENERATION_EVENT_TYPES = frozenset({
    GenerationEventType.GENERATION_COMPLETED,
    GenerationEventType.GENERATION_FAILED,
    GenerationEventType.GENERATION_CANCELLED,
    GenerationEventType.GENERATION_PAUSED,
})
