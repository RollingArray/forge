"""Tests for canonical automatic population input handling."""

from app.models.population_mode_model import PopulationMode
from app.services.population.adapter import build_population_inputs
from app.services.population.planning.resolution import _normalize_population


def test_adapter_emits_canonical_auto_population_value() -> None:
    result = build_population_inputs(
        {
            "entities": [
                {"name": "AUTO_ENTITY", "population": {"count": None}},
            ],
        }
    )

    assert result == {"AUTO_ENTITY": PopulationMode.AUTO.value}


def test_normalize_population_accepts_auto_string_case_insensitively() -> None:
    for value in ("AUTO", "auto", "Auto"):
        population = _normalize_population("ENTITY", value)

        assert population.mode is PopulationMode.AUTO


def test_normalize_population_accepts_auto_count_case_insensitively() -> None:
    for value in ("AUTO", "auto", "Auto"):
        population = _normalize_population(
            "ENTITY",
            {"count": value},
        )

        assert population.mode is PopulationMode.AUTO
