import pytest

from app.services.population.allocation import planning
from app.services.population.allocation.planning import ScalablePlannerMode


@pytest.fixture
def planner_input_dependencies(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(planning, "build_entities_metadata", lambda specification: {})
    monkeypatch.setattr(planning, "build_dependencies_by_entity", lambda specification: {})


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        (ScalablePlannerMode.BASELINE_ONE, 1),
        (ScalablePlannerMode.AUTO, "AUTO"),
    ],
)
def test_planner_inputs_apply_scalable_mode_only_to_scalable_entities(
    planner_input_dependencies: None,
    mode: ScalablePlannerMode,
    expected: int | str,
) -> None:
    result = planning._planner_inputs(
        specification={"relationships": []},
        counts={"FIXED_ENTITY": 12, "SCALABLE_ENTITY": 7},
        scaling={"FIXED_ENTITY": "FIXED", "SCALABLE_ENTITY": "SCALABLE"},
        scalable_mode=mode,
    )

    assert result["populations"] == {
        "FIXED_ENTITY": 12,
        "SCALABLE_ENTITY": expected,
    }


def test_planner_inputs_rejects_non_enum_mode(
    planner_input_dependencies: None,
) -> None:
    with pytest.raises(ValueError, match="Unsupported scalable planner mode: UNKNOWN"):
        planning._planner_inputs(
            specification={},
            counts={"ENTITY": 1},
            scaling={"ENTITY": "SCALABLE"},
            scalable_mode="UNKNOWN",  # type: ignore[arg-type]
        )
