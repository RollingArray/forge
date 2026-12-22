"""Generation Executor Errors

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines exceptions raised when production generation execution fails.

Responsibilities:
-----------------
- Provide a dedicated generation execution error type.
- Give executor components a shared exception contract.
- Distinguish execution failures from other generation lifecycle errors."""

class GenerationExecutionError(RuntimeError):
    """Raised when production generation execution fails."""
