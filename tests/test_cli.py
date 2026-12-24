import json
import subprocess
import sys

import pytest
from conftest import EXAMPLES

from rubric_validator import __version__
from rubric_validator.cli import main


def run(*args):
    return main([str(a) for a in args])


def test_clean_unit_exits_zero(files, capsys):
    assert run(*files) == 0
    assert "4 of 4 criteria covered by 2 tasks" in capsys.readouterr().out


def test_errors_exit_one(files, tasks, capsys):
    tasks[0]["criteria"].append("AC9.9")
    files[1].write_text(json.dumps(tasks), encoding="utf-8")
    assert run(*files) == 1
    assert "orphan-reference" in capsys.readouterr().out


def test_strict_turns_warnings_into_a_failure(files):
    assert run(*files, "--max-weight", "10") == 0
    assert run(*files, "--max-weight", "10", "--strict") == 1
    assert run(*files, "--strict") == 0


def test_max_tasks_flag(files, tasks, capsys):
    tasks[1]["criteria"].append("AC1.1")
    files[1].write_text(json.dumps(tasks), encoding="utf-8")
    run(*files, "--max-tasks", "1")
    assert "the limit is 1" in capsys.readouterr().out


def test_json_output(files, capsys):
    assert run(*files, "--json") == 0
    data = json.loads(capsys.readouterr().out)
    assert data["totals"] == {
        "outcomes": 2, "criteria": 4, "criteria_covered": 4, "tasks": 2, "errors": 0, "warnings": 0,
    }
    assert data["coverage"][0] == {
        "criterion": "AC1.1", "outcome": "LO1", "text": "One", "tasks": ["T1"], "weight_share": 25.0,
    }


def test_out_writes_markdown(files, tmp_path):
    out = tmp_path / "coverage.md"
    assert run(*files, "--out", out) == 0
    text = out.read_text(encoding="utf-8")
    assert "| LO1 | AC1.1 | X |  | 1 | 25.0% |" in text
    assert b"\r\n" not in out.read_bytes()


def test_markup_in_input_is_escaped(files, tasks, tmp_path):
    tasks[0]["title"] = "a|b <img src=x>\n[link](x)"
    files[1].write_text(json.dumps(tasks), encoding="utf-8")
    out = tmp_path / "coverage.md"
    run(*files, "--out", out)
    assert r"| T1 | a\|b &lt;img src=x&gt; \[link\](x) | 50 |" in out.read_text(encoding="utf-8")


def test_out_never_replaces_an_input(files, capsys):
    before = files[0].read_bytes()
    assert run(*files, "--out", files[0]) == 2
    assert files[0].read_bytes() == before
    assert "overwrite an input" in capsys.readouterr().err


def test_out_folder_must_exist(files, tmp_path, capsys):
    assert run(*files, "--out", tmp_path / "none" / "c.md") == 2
    assert "cannot write" in capsys.readouterr().err


def test_missing_input_exits_two(tmp_path, capsys):
    assert run(tmp_path / "none.json") == 2
    assert "cannot read" in capsys.readouterr().err


@pytest.mark.parametrize("flags", [["--max-tasks", "0"], ["--max-weight", "0"], ["--max-weight", "nan"]])
def test_bad_limits_exit_two(files, flags):
    with pytest.raises(SystemExit) as exc:
        run(*files, *flags)
    assert exc.value.code == 2


def test_sample_report_is_current(tmp_path):
    out = tmp_path / "coverage.md"
    assert run(EXAMPLES / "sample_unit.json", EXAMPLES / "sample_tasks.csv", "--out", out) == 1
    assert out.read_text(encoding="utf-8") == (EXAMPLES / "coverage_report.md").read_text(encoding="utf-8")


def test_module_entry_point():
    result = subprocess.run(
        [sys.executable, "-m", "rubric_validator", "--version"],
        capture_output=True, text=True, cwd=EXAMPLES.parent,
    )
    assert result.stdout.strip() == f"rubric-validator {__version__}"
