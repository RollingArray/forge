"""
Specification replacement helpers.

Author:
-------
Ranjoy Sen

Purpose:
--------
Organize FORGE specification API functionality.

Responsibilities:
-----------------
- Calculate deterministic replacement CSV digests.
- Build replacement preview and validation summaries.
- Share replacement-specific helper logic across endpoints.
"""
import hashlib
import json

def _replacement_summary(specification: dict) -> dict[str, int]:
    """Return counts for the five complete replacement sections."""
    entities = specification.get("entities", [])
    return {
        "entities": len(entities),
        "fields_and_keys": sum(
            len(entity.get("fields", []))
            for entity in entities
            if isinstance(entity, dict)
            and isinstance(entity.get("fields", []), list)
        ),
        "foreign_keys": len(specification.get("foreign_keys", [])),
        "relationships": len(specification.get("relationships", [])),
        "constraints": len(specification.get("constraints", [])),
    }

def _replacement_csv_digest(csv_sections: dict[str, str]) -> str:
    """Hash the exact normalized CSV request payload."""
    canonical_csv = json.dumps(
        csv_sections,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical_csv).hexdigest()
