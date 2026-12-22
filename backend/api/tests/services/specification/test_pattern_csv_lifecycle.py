import csv
import io

import pytest

from app.services.specification.csv.export_service import (
    SpecificationCsvExportService,
)
from app.services.specification.csv.replacement.service import (
    SpecificationCsvReplacementService,
)
from app.services.specification.imports.service import (
    SpecificationImportService,
)


PATTERNS = [
    "CTR-(IN|US|UK)-{2026..2030}-#{6}",
    "  PRD-#{6}  ",
    "CUS-####",
    r"(IN|US|UK|Q\A)-####",
    r"REF-\#-####",
    "{2021..2025}/{01..12}/{01..31}",
    "{2026..2030}/{01..12}/{01..31}",
    "########",
    "BU-AA",
    "PL-aa",
    "{A..Z}{A..Z}",
    "{a..z}{a..z}",
    "PRD-XXX-###",
    "PRD-{A..Z}-#{4}",
    "REV-AA##",
    "LOT-#{6}",
    r"(\AB|CD){2}",
    "APP-AAA-####",
    "PN-AAAA-####",
    r"B\ATCH-#{2,6}",
    "BOM-####-aa",
    "BOM-{0001..9999}",
    "SUP-XXX###",
    "SUP-{A..Z}{A..Z}-####",
    "SPN-AA-####",
    "PO-####-XXXX",
    "##/##/####",
    "WO-AAA-####",
    "OP-aa-XX##",
    "##:##:##",
    "BATCH-#{2,6}",
]


def make_specification(pattern):
    return {
        "version": "1.0",
        "model": {
            "name": "APG CSV Lifecycle Test",
            "description": "Pattern preservation regression test",
        },
        "generation": {"seed": 42},
        "entities": [{
            "name": "ITEM",
            "fields": [{
                "name": "ITEM_CODE",
                "type": "STRING",
                "generation": {
                    "strategy": "RANDOM",
                    "generator": "PATTERN",
                    "parameters": {
                        "pattern": pattern,
                        "custom_parameter": {
                            "preserve": True,
                        },
                    },
                },
                "custom_field_metadata": {
                    "owner": "APG",
                },
            }],
        }],
        "foreign_keys": [],
        "relationships": [],
        "constraints": [],
    }


def get_pattern(specification):
    return (
        specification["entities"][0]["fields"][0]
        ["generation"]["parameters"]["pattern"]
    )


@pytest.mark.parametrize("pattern", PATTERNS)
def test_export_preserves_apg_pattern_exactly(pattern):
    exported = SpecificationCsvExportService().export(
        make_specification(pattern)
    )

    rows = list(csv.DictReader(
        io.StringIO(exported["fields_and_keys"])
    ))

    assert len(rows) == 1
    assert rows[0]["pattern"] == pattern


@pytest.mark.parametrize("pattern", PATTERNS)
def test_import_preserves_apg_pattern_exactly(pattern):
    exported = SpecificationCsvExportService().export(
        make_specification(pattern)
    )

    result = SpecificationImportService().parse_and_convert(
        exported
    )

    assert result["issues"] == []

    imported_field = result["converted"][
        "fields_and_keys"
    ][0]["field"]

    assert (
        imported_field["generation"]["parameters"]["pattern"]
        == pattern
    )


def test_replacement_preserves_pattern_and_unrelated_metadata():
    original_pattern = "CTR-(IN|US|UK)-{2026..2030}-#{6}"
    updated_pattern = "  PRD-#{6}  "

    original = make_specification(original_pattern)
    exported = SpecificationCsvExportService().export(original)

    reader = csv.DictReader(
        io.StringIO(exported["fields_and_keys"])
    )
    rows = list(reader)

    rows[0]["pattern"] = updated_pattern

    output = io.StringIO(newline="")
    writer = csv.DictWriter(
        output,
        fieldnames=reader.fieldnames,
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(rows)

    exported["fields_and_keys"] = output.getvalue()

    result = SpecificationCsvReplacementService().convert(
        exported,
        original,
    )

    assert result["issues"] == []

    candidate_field = result["specification"][
        "entities"
    ][0]["fields"][0]

    assert get_pattern(result["specification"]) == updated_pattern

    parameters = candidate_field["generation"]["parameters"]
    assert parameters["custom_parameter"] == {
        "preserve": True,
    }
    assert candidate_field["custom_field_metadata"] == {
        "owner": "APG",
    }


@pytest.mark.parametrize("pattern", PATTERNS)
def test_export_replacement_export_round_trip(pattern):
    original = make_specification(pattern)
    exporter = SpecificationCsvExportService()
    replacer = SpecificationCsvReplacementService()

    first_export = exporter.export(original)

    replacement = replacer.convert(
        first_export,
        original,
    )

    assert replacement["issues"] == []
    assert get_pattern(replacement["specification"]) == pattern

    second_export = exporter.export(
        replacement["specification"]
    )

    rows = list(csv.DictReader(
        io.StringIO(second_export["fields_and_keys"])
    ))

    assert rows[0]["pattern"] == pattern
