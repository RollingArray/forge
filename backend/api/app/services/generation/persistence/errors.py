"""
File: generation_persistence_errors.py
Generation Persistence Errors

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines domain exceptions for generation persistence and artifact integrity operations.

Responsibilities:
-----------------
- Represent checkpoint and job-record persistence failures.
- Identify corrupt, invalid, or mismatched persisted state.
- Represent input snapshot and artifact integrity errors.
"""


class GenerationPersistenceError(RuntimeError):
    """Base class for generation persistence failures."""


class PersistenceOperationError(GenerationPersistenceError):
    """A filesystem persistence operation failed."""


class CheckpointError(GenerationPersistenceError):
    """Base class for checkpoint failures."""


class CheckpointNotFoundError(CheckpointError):
    """The requested checkpoint does not exist."""


class CheckpointCorruptError(CheckpointError):
    """The checkpoint cannot be parsed or is structurally corrupt."""


class CheckpointValidationError(CheckpointError):
    """The checkpoint violates the persistence schema or invariants."""


class CheckpointIdentityMismatchError(CheckpointError):
    """The checkpoint belongs to a different generation identity."""


class ArtifactIntegrityError(GenerationPersistenceError):
    """A persisted artifact is missing or fails integrity verification."""


class JobRecordCorruptError(GenerationPersistenceError):
    """A persisted job record contains invalid or unreadable content."""


class JobRecordValidationError(GenerationPersistenceError):
    """A persisted job record violates its schema or identity."""


class InputSnapshotError(GenerationPersistenceError):
    """Base class for generation input snapshot failures."""


class InputSnapshotAlreadyExistsError(InputSnapshotError):
    """An immutable generation input snapshot already exists."""


class InputSnapshotCorruptError(InputSnapshotError):
    """A generation input snapshot contains unreadable or corrupt content."""


class InputSnapshotValidationError(InputSnapshotError):
    """A generation input snapshot violates its persistence schema."""


class InputSnapshotIdentityMismatchError(InputSnapshotError):
    """A generation input snapshot belongs to another job identity."""
