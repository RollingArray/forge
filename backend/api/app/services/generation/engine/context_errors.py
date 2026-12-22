"""Generation Context Integrity Errors

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines integrity exceptions raised by generation context registries.

Responsibilities:
-----------------
- Represent conflicts in registered identity keys and row positions.
- Provide a dedicated error type for generation context integrity failures.
- Give context registry operations a consistent exception contract."""

class GenerationContextIntegrityError(ValueError):
    """Raised when generated identity keys conflict with registered row positions."""
