"""
Specification Import Merge Package

Author:
-------
Ranjoy Sen

Purpose:
--------
Expose the shared context and ordered operations used to merge imported
Specification Wizard data into an existing FORGE specification.

Responsibilities:
-----------------
- Export the shared merge context.
- Expose entity, field, and identity merge operations.
- Expose foreign-key, relationship, and constraint merge operations.
- Provide a stable package interface for the import service.
"""

from .context import MergeContext
from .entity_merger import merge_entities
from .identity_initializer import initialize_identity_maps
from .field_merger import merge_fields
from .identity_finalizer import finalize_identities
from .foreign_key_merger import merge_foreign_keys
from .relationship_merger import merge_relationships
from .constraint_merger import merge_constraints
