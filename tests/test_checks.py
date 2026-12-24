import pytest

from rubric_validator.checks import run_checks, weight_shares
from rubric_validator.loader import Matrix, parse_tasks_json, parse_unit


def criterion(unit, outcome, index):
    return unit["learning_outcomes"][outcome]["criteria"][index]


def test_clean_unit_has_no_findings(audit, unit, tasks):
    assert audit(unit, tasks) == []


def test_unmapped_criterion(audit, unit, tasks):
    tasks[1]["criteria"] = ["AC2.1"]
    assert audit(unit, tasks, max_weight=100) == [("unmapped-criterion", "error", "AC2.2")]


def test_outcome_with_no_tasks_is_reported_with_its_criteria(audit, unit, tasks):
    tasks[1]["criteria"] = ["AC1.1", "AC1.2"]
    assert audit(unit, tasks, max_weight=100) == [
        ("unmapped-outcome", "error", "LO2"),
        ("unmapped-criterion", "error", "AC2.1"),
        ("unmapped-criterion", "error", "AC2.2"),
    ]


def test_empty_task_list_leaves_everything_unmapped(audit, unit):
    assert len(audit(unit, [])) == 6


def test_orphan_reference(audit, unit, tasks):
    tasks[0]["criteria"].append("AC9.9")
    assert audit(unit, tasks) == [("orphan-reference", "error", "T1")]


@pytest.mark.parametrize(
    "ref, hint",
    [
        ("ac 1.1", "Did you mean 'AC1.1'?"),
        ("LO1", "It is a learning outcome"),
        ("AC3.1", None),
    ],
)
def test_orphan_hint(unit, tasks, ref, hint):
    tasks[0]["criteria"].append(ref)
    matrix = Matrix(parse_unit(unit, "u"), parse_tasks_json(tasks, "t")[0])
    message = run_checks(matrix)[0].message
    if hint:
        assert hint in message
    else:
        assert message.endswith("not a criterion in UNIT-101.")


def test_task_without_criteria(audit, unit, tasks):
    tasks.append({"task_id": "T3", "criteria": [], "weight": 0})
    assert audit(unit, tasks) == [("empty-task", "warning", "T3")]


def test_overused_criterion_only_above_the_limit(audit, unit, tasks):
    tasks[1]["criteria"].append("AC1.1")
    assert audit(unit, tasks, max_tasks=2, max_weight=100) == []
    assert audit(unit, tasks, max_tasks=1, max_weight=100) == [("overused-criterion", "warning", "AC1.1")]


def test_repeated_reference_counts_as_one_task(audit, unit, tasks):
    tasks[0]["criteria"].append("AC1.1")
    assert audit(unit, tasks, max_tasks=1) == [("repeated-reference", "warning", "T1")]


def test_weight_share_limit_is_inclusive(audit, unit, tasks):
    assert audit(unit, tasks, max_weight=25) == []
    found = audit(unit, tasks, max_weight=24.9)
    assert [f[0] for f in found] == ["overweight-criterion"] * 4


def test_weight_shares_use_the_actual_total(unit, tasks):
    tasks[0]["weight"], tasks[1]["weight"] = 30, 10
    matrix = Matrix(parse_unit(unit, "u"), parse_tasks_json(tasks, "t")[0])
    assert weight_shares(matrix) == pytest.approx({"AC1.1": 37.5, "AC1.2": 37.5, "AC2.1": 12.5, "AC2.2": 12.5})
    assert [f.check for f in run_checks(matrix, max_weight=100)] == ["weight-total"]


def test_orphan_keeps_its_part_of_the_weight(unit, tasks):
    tasks[0]["criteria"] = ["AC1.1", "AC9.9"]
    matrix = Matrix(parse_unit(unit, "u"), parse_tasks_json(tasks, "t")[0])
    assert weight_shares(matrix)["AC1.1"] == 25


def test_one_missing_weight_stops_the_share_check(audit, unit, tasks):
    del tasks[1]["weight"]
    assert audit(unit, tasks, max_weight=1) == [("missing-weight", "warning", "T2")]


def test_no_weights_at_all_is_allowed(audit, unit, tasks):
    for task in tasks:
        del task["weight"]
    assert audit(unit, tasks, max_weight=1) == []


@pytest.mark.parametrize("value", ["", "   ", None])
def test_blank_descriptor(audit, unit, tasks, value):
    criterion(unit, 0, 0)["descriptors"]["Merit"] = value
    assert audit(unit, tasks) == [("missing-descriptor", "error", "AC1.1")]


def test_absent_descriptors_are_reported_per_band(audit, unit, tasks):
    del criterion(unit, 0, 0)["descriptors"]
    assert audit(unit, tasks) == [("missing-descriptor", "error", "AC1.1")] * 2


def test_criterion_can_use_fewer_bands(audit, unit, tasks):
    criterion(unit, 0, 0).update(bands=["Pass"], descriptors={"Pass": "p"})
    assert audit(unit, tasks) == []


def test_misspelt_band_in_descriptors(audit, unit, tasks):
    criterion(unit, 0, 0)["descriptors"] = {"Pass": "p", "Merrit": "m"}
    assert audit(unit, tasks) == [
        ("invalid-band", "error", "AC1.1"),
        ("missing-descriptor", "error", "AC1.1"),
    ]


def test_invalid_task_band(audit, unit, tasks):
    tasks[0]["band"] = "Credit"
    assert audit(unit, tasks) == [("invalid-band", "error", "T1")]


@pytest.mark.parametrize("level", [2, 9, "three"])
def test_invalid_task_level(audit, unit, tasks, level):
    tasks[0]["level"] = level
    assert audit(unit, tasks) == [("invalid-level", "error", "T1")]


def test_invalid_unit_level(audit, unit, tasks):
    unit["level"] = 12
    for task in tasks:
        del task["level"]
    assert audit(unit, tasks) == [("invalid-level", "error", "UNIT-101")]


def test_allowed_levels_can_be_replaced(audit, unit, tasks):
    unit.update(level="Year 1", allowed_levels=["Year 1", "Year 2"])
    for task in tasks:
        task["level"] = "Year 1"
    assert audit(unit, tasks) == []


def test_errors_come_before_warnings(audit, unit, tasks):
    tasks[0]["criteria"] += ["AC1.1"]
    tasks[1]["band"] = "Credit"
    assert [f[1] for f in audit(unit, tasks)] == ["error", "warning"]
