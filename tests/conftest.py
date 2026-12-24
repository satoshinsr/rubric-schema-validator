import copy
import json
from pathlib import Path

import pytest

from rubric_validator.checks import run_checks
from rubric_validator.loader import Matrix, parse_tasks_json, parse_unit

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"

UNIT = {
    "unit_code": "UNIT-101",
    "title": "Test unit",
    "level": 3,
    "bands": ["Pass", "Merit"],
    "learning_outcomes": [
        {"id": "LO1", "title": "First", "criteria": [
            {"id": "AC1.1", "text": "One", "descriptors": {"Pass": "p", "Merit": "m"}},
            {"id": "AC1.2", "text": "Two", "descriptors": {"Pass": "p", "Merit": "m"}},
        ]},
        {"id": "LO2", "title": "Second", "criteria": [
            {"id": "AC2.1", "text": "Three", "descriptors": {"Pass": "p", "Merit": "m"}},
            {"id": "AC2.2", "text": "Four", "descriptors": {"Pass": "p", "Merit": "m"}},
        ]},
    ],
}
TASKS = [
    {"task_id": "T1", "title": "A", "criteria": ["AC1.1", "AC1.2"], "weight": 50, "band": "Merit", "level": 3},
    {"task_id": "T2", "title": "B", "criteria": ["AC2.1", "AC2.2"], "weight": 50, "band": "Pass", "level": 3},
]


@pytest.fixture
def unit():
    return copy.deepcopy(UNIT)


@pytest.fixture
def tasks():
    return copy.deepcopy(TASKS)


@pytest.fixture
def audit():
    """Run every check on raw dictionaries and return (check, severity, ref) tuples."""

    def run(unit, tasks, **limits):
        matrix = Matrix(parse_unit(unit, "unit.json"), parse_tasks_json(tasks, "tasks.json")[0])
        return [(f.check, f.severity, f.ref) for f in run_checks(matrix, **limits)]

    return run


@pytest.fixture
def files(tmp_path, unit, tasks):
    """Write the clean unit and tasks to disk and return both paths."""
    unit_path, tasks_path = tmp_path / "unit.json", tmp_path / "tasks.json"
    unit_path.write_text(json.dumps(unit), encoding="utf-8")
    tasks_path.write_text(json.dumps(tasks), encoding="utf-8")
    return unit_path, tasks_path
