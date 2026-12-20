"""
Generation Error

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines the common exception raised when a field value cannot be
generated from its specification.

Responsibilities:
-----------------
- Provide a stable exception type for scalar generation failures.
- Allow generation modules to share a common error contract.
- Preserve compatibility through the generator module export.
"""


class GenerationError(ValueError):
    """Raised when a field cannot be generated from its specification."""
