"""FORGE generation constants.

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines shared constants controlling generation behavior, chunking,
semantic generation orchestration, and algorithm versioning.

Responsibilities:
-----------------
- Define default generation chunk sizing.
- Maintain the generation algorithm version identifier.
- Configure semantic generation batch and retry behavior.
- Define semantic generation limits and execution tuning values.
"""

SEMANTIC_VOCABULARY_SIZE = 50

# Number of rows generated and committed in each generation chunk.
DEFAULT_GENERATION_CHUNK_SIZE = 1000

# Version of the generation behavior used for checkpoint identity.
GENERATION_ALGORITHM_VERSION = "forge-generation-v2"


# Semantic generation orchestration.
# These values guide execution and forecasting, not a global call ceiling.
SEMANTIC_BATCH_SIZE = 30
SEMANTIC_RETRY_OVERHEAD = 5
SEMANTIC_MAX_STALLED_CALLS = 2
SEMANTIC_YIELD_WINDOW = 5
SEMANTIC_MAX_ADAPTIVE_BATCH_SIZE = 120
