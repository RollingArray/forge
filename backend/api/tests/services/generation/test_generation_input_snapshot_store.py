"""
File: test_generation_input_snapshot_store.py
Generation Input Snapshot Store Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies immutable input snapshot persistence and integrity checks.

Responsibilities:
-----------------
- Test snapshot initialization and retrieval.
- Verify create-only behavior and specification hash validation.
- Check rejection of corrupt or invalid snapshot records.
"""
from datetime import datetime, timezone
import json

import pytest

from app.models.generation_persistence import GenerationJobInputSnapshot
from app.services.generation.persistence.checkpoint_store import compute_specification_hash
from app.services.generation.persistence.input_snapshot_store import (
    GenerationInputSnapshotStore,
)
from app.services.generation.persistence.errors import (
    InputSnapshotAlreadyExistsError,
    InputSnapshotCorruptError,
    InputSnapshotValidationError,
)


DATA_MODEL_ID = "MODEL-SNAPSHOT-TEST"
JOB_ID = "JOB-SNAPSHOT-TEST"

SPECIFICATION = {
    "name": "Snapshot Test",
    "generation": {"seed": 42},
    "entities": [{"name": "ORGANIZATION", "records": 10}],
}


def make_snapshot(specification=None):
    payload = specification if specification is not None else SPECIFICATION
    return GenerationJobInputSnapshot(
        data_model_id=DATA_MODEL_ID,
        job_id=JOB_ID,
        specification=payload,
        specification_hash=compute_specification_hash(payload),
        created_at=datetime.now(timezone.utc),
    )


def make_store(tmp_path):
    store = GenerationInputSnapshotStore()
    store._root = tmp_path
    return store


def test_initialize_and_get_round_trip_snapshot(tmp_path):
    store = make_store(tmp_path)
    snapshot = make_snapshot()

    store.initialize(snapshot)

    loaded = store.get(DATA_MODEL_ID, JOB_ID)

    assert loaded is not None
    assert loaded.data_model_id == DATA_MODEL_ID
    assert loaded.job_id == JOB_ID
    assert loaded.specification == SPECIFICATION
    assert loaded.specification_hash == compute_specification_hash(SPECIFICATION)


def test_get_returns_none_when_snapshot_is_missing(tmp_path):
    store = make_store(tmp_path)

    assert store.get(DATA_MODEL_ID, JOB_ID) is None


def test_initialize_rejects_overwriting_existing_snapshot(tmp_path):
    store = make_store(tmp_path)
    original = make_snapshot()
    store.initialize(original)

    replacement_specification = {
        "name": "Changed",
        "generation": {"seed": 99},
        "entities": [],
    }

    with pytest.raises(InputSnapshotAlreadyExistsError):
        store.initialize(make_snapshot(replacement_specification))

    loaded = store.get(DATA_MODEL_ID, JOB_ID)
    assert loaded is not None
    assert loaded.specification == SPECIFICATION


def test_get_rejects_snapshot_content_that_no_longer_matches_hash(tmp_path):
    store = make_store(tmp_path)
    store.initialize(make_snapshot())

    path = store._snapshot_path(DATA_MODEL_ID, JOB_ID)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["specification"]["generation"]["seed"] = 777
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(InputSnapshotCorruptError, match="hash mismatch"):
        store.get(DATA_MODEL_ID, JOB_ID)


def test_get_rejects_invalid_json(tmp_path):
    store = make_store(tmp_path)
    path = store._snapshot_path(DATA_MODEL_ID, JOB_ID)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not-json", encoding="utf-8")

    with pytest.raises(InputSnapshotCorruptError, match="invalid JSON"):
        store.get(DATA_MODEL_ID, JOB_ID)


def test_initialize_rejects_snapshot_with_incorrect_hash(tmp_path):
    store = make_store(tmp_path)
    snapshot = make_snapshot()
    invalid_snapshot = snapshot.model_copy(
        update={"specification_hash": "0" * 64}
    )

    with pytest.raises(InputSnapshotValidationError, match="does not match"):
        store.initialize(invalid_snapshot)
