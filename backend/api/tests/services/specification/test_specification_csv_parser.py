from app.services.specification_csv_parser import (
    SpecificationCsvParser,
)


def test_pattern_column_preserves_leading_and_trailing_whitespace():
    result = SpecificationCsvParser.parse_section(
        section="fields_and_keys",
        content=(
            "entity,field,type,pattern\n"
            'ITEM,ITEM_CODE,STRING,"  PRD-#{6}  "\n'
        ),
        expected_headers=("entity", "field", "type", "pattern"),
        required_headers=("entity", "field", "type"),
    )

    assert result["errors"] == []
    assert result["rows"][0]["values"]["pattern"] == "  PRD-#{6}  "


def test_other_csv_columns_continue_to_be_trimmed():
    result = SpecificationCsvParser.parse_section(
        section="fields_and_keys",
        content=(
            "entity,field,type,pattern\n"
            ' ITEM , ITEM_CODE , STRING ,"  PRD-#{6}  "\n'
        ),
        expected_headers=("entity", "field", "type", "pattern"),
        required_headers=("entity", "field", "type"),
    )

    values = result["rows"][0]["values"]

    assert values["entity"] == "ITEM"
    assert values["field"] == "ITEM_CODE"
    assert values["type"] == "STRING"
    assert values["pattern"] == "  PRD-#{6}  "


def test_whitespace_only_pattern_is_preserved_by_parser():
    result = SpecificationCsvParser.parse_section(
        section="fields_and_keys",
        content=(
            "entity,field,type,pattern\n"
            'ITEM,ITEM_CODE,STRING,"   "\n'
        ),
        expected_headers=("entity", "field", "type", "pattern"),
        required_headers=("entity", "field", "type"),
    )

    assert result["errors"] == []
    assert result["rows"][0]["values"]["pattern"] == "   "
