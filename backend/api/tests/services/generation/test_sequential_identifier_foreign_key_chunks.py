from __future__ import annotations

from app.services.generation.engine.context import GenerationContext
from app.services.generation.engine.entity_generator import EntityGenerator


def _allocate_chunk(
    *,
    generator: EntityGenerator,
    target_rows: int,
    row_start: int,
    row_count: int,
    fields: list[dict],
    identity_fields: tuple[str, ...],
    context: GenerationContext,
    foreign_keys: list[dict] | None = None,
) -> list[dict]:
    return generator._allocate_fk_identity(
        target_rows=target_rows,
        row_start=row_start,
        row_count=row_count,
        identity_fields=identity_fields,
        foreign_keys=foreign_keys or [],
        context=context,
        fields=fields,
    )


def test_non_default_parent_sequential_ids_resolve_child_foreign_keys_across_chunks():
    target_rows = 5
    chunk_ranges = ((0, 2), (2, 3))
    context = GenerationContext()

    parent_generator = EntityGenerator(seed=42)
    parent_fields = [
        {
            "name": "CUSTOMER_ID",
            "type": "IDENTIFIER",
            "identity": {
                "strategy": "SEQUENTIAL_ID",
                "start": 8001,
            },
        }
    ]

    parent_rows = []

    # Generate and register the parent key space in two chunks.
    for row_start, row_count in chunk_ranges:
        rows = _allocate_chunk(
            generator=parent_generator,
            target_rows=target_rows,
            row_start=row_start,
            row_count=row_count,
            fields=parent_fields,
            identity_fields=("CUSTOMER_ID",),
            context=context,
        )

        parent_rows.extend(rows)
        context.add_rows(
            entity_name="CUSTOMER",
            row_start=row_start,
            rows=rows,
            identity_fields=("CUSTOMER_ID",),
        )

    expected_parent_ids = {8001, 8002, 8003, 8004, 8005}

    assert [row["CUSTOMER_ID"] for row in parent_rows] == sorted(
        expected_parent_ids
    )

    # The child field resolves against the parent's generated key space.
    child_generator = EntityGenerator(seed=42)
    child_fields = [
        {
            "name": "CUSTOMER_ID",
            "type": "IDENTIFIER",
            "identity": {},
        }
    ]
    foreign_keys = [
        {
            "child_fields": ["CUSTOMER_ID"],
            "parent_entity": "CUSTOMER",
            "parent_fields": ["CUSTOMER_ID"],
        }
    ]

    child_rows = []

    # Allocate child references in two chunks as well.
    for row_start, row_count in chunk_ranges:
        rows = _allocate_chunk(
            generator=child_generator,
            target_rows=target_rows,
            row_start=row_start,
            row_count=row_count,
            fields=child_fields,
            identity_fields=("CUSTOMER_ID",),
            foreign_keys=foreign_keys,
            context=context,
        )
        child_rows.extend(rows)

    assert len(child_rows) == target_rows
    assert {
        row["CUSTOMER_ID"] for row in child_rows
    }.issubset(expected_parent_ids)
    assert len({
        row["CUSTOMER_ID"] for row in child_rows
    }) == target_rows
