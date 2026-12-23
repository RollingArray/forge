"""File: normalization.py

Data Model Normalization

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide normalization helpers for FORGE data model operations.

Responsibilities:
-----------------
- Normalize data model tags.
- Remove empty tags.
- Deduplicate tags without changing their original casing.
- Enforce the maximum tag count.
"""

def normalize_tags(tags: list[str]) -> list[str]:
    """Normalize and deduplicate Data Model tags."""

    normalized_tags: list[str] = []

    for tag in tags:
        normalized_tag = tag.strip()

        if not normalized_tag:
            continue

        if normalized_tag.lower() in {
            existing.lower()
            for existing in normalized_tags
        }:
            continue

        normalized_tags.append(normalized_tag)

    return normalized_tags[:20]
