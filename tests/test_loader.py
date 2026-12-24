import json

import pytest

from rubric_validator.loader import LoadError, load_matrix, parse_tasks_csv, parse_tasks_json, parse_unit


def test_csv_and_json_give_the_same_tasks(tasks):
    text = (
        "task_id,title,criteria,weight,band,level\n"
        "T1,A,AC1.1;AC1.2,50,Merit,3\n"
        'T2,B,"AC2.1, AC2.2",50%,Pass,3\n'
    )
    assert parse_tasks_csv(text, "t.csv")[0] == parse_tasks_json(tasks, "t.json")[0]


def test_csv_rows_with_the_same_task_are_joined():
    text = "task_id,criteria,weight\nT1,AC1.1,40\nT1,AC1.2,\n\n,,\nT2,AC2.1,60\n"
    first, second = parse_tasks_csv(text, "t.csv")[0]
    assert (first.criteria, first.weight) == (["AC1.1", "AC1.2"], 40)
    assert second.criteria == ["AC2.1"]


def test_unknown_column_is_noted():
    _, notes = parse_tasks_csv("task_id,criteria,wieght\nT1,AC1.1,40\n", "t.csv")
    assert notes == ["t.csv: ignored unknown task fields: wieght"]


@pytest.mark.parametrize(
    "text, message",
    [
        ("", "missing column 'task_id'"),
        ("task_id,title\nT1,A\n", "missing column 'criteria'"),
        ("task_id,criteria,criteria\n", "more than once"),
        ("task_id,criteria\nT1,AC1.1,AC1.2\n", "more cells than the header"),
        ("task_id,criteria\n,AC1.1\n", "'task_id' is missing"),
        ("task_id,criteria,weight\nT1,AC1.1,lots\n", "weight must be"),
        ("task_id,criteria,weight\nT1,AC1.1,40\nT1,AC1.2,50\n", "two values for 'weight'"),
        ('task_id,criteria\nT1,"AC1.1\n', "line"),
    ],
)
def test_bad_csv(text, message):
    with pytest.raises(LoadError, match=message):
        parse_tasks_csv(text, "t.csv")


@pytest.mark.parametrize("weight", [-1, True, float("nan"), float("inf"), [1]])
def test_bad_weight(weight):
    with pytest.raises(LoadError, match="weight must be"):
        parse_tasks_json([{"task_id": "T1", "criteria": [], "weight": weight}], "t.json")


def test_duplicate_task_id_in_json(tasks):
    with pytest.raises(LoadError, match="'T1' appears more than once"):
        parse_tasks_json([tasks[0], tasks[0]], "t.json")


@pytest.mark.parametrize(
    "key, value",
    [
        ("unit_code", ""),
        ("bands", []),
        ("bands", ["Pass", "Pass"]),
        ("bands", "Pass"),
        ("allowed_levels", []),
        ("learning_outcomes", []),
        ("learning_outcomes", [{"id": "LO1", "criteria": []}]),
        ("learning_outcomes", [{"id": "LO1", "criteria": [{"text": "no id"}]}]),
        ("learning_outcomes", [{"id": "LO1", "criteria": [{"id": "A"}, {"id": "A"}]}]),
        ("learning_outcomes", [{"id": "LO1", "criteria": [{"id": "A", "descriptors": ["x"]}]}]),
    ],
)
def test_bad_unit(unit, key, value):
    unit[key] = value
    with pytest.raises(LoadError):
        parse_unit(unit, "u.json")


def test_repeated_json_key_is_refused(tmp_path):
    path = tmp_path / "unit.json"
    path.write_text('{"bands": ["Pass"], "bands": ["Merit"]}', encoding="utf-8")
    with pytest.raises(LoadError, match="'bands' appears more than once"):
        load_matrix(path)


def test_tasks_inside_the_unit_file(tmp_path, unit, tasks):
    path = tmp_path / "unit.json"
    path.write_text(json.dumps({**unit, "tasks": tasks}), encoding="utf-8")
    assert [t.id for t in load_matrix(path).tasks] == ["T1", "T2"]
    with pytest.raises(LoadError, match="already has a 'tasks' list"):
        load_matrix(path, tmp_path / "tasks.csv")


def test_no_tasks_anywhere(files):
    with pytest.raises(LoadError, match="no tasks file given"):
        load_matrix(files[0])


def test_excel_csv_with_byte_order_mark(files, tmp_path):
    path = tmp_path / "tasks.csv"
    path.write_bytes("task_id,criteria\r\nT1,AC1.1\r\n".encode("utf-8-sig"))
    assert load_matrix(files[0], path).tasks[0].id == "T1"


def test_csv_in_another_encoding(files, tmp_path):
    path = tmp_path / "tasks.csv"
    path.write_bytes("task_id,title,criteria\nT1,Café,AC1.1\n".encode("cp1252"))
    with pytest.raises(LoadError, match="not UTF-8"):
        load_matrix(files[0], path)
