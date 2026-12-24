"""Read a unit spec and its tasks into plain objects.

Anything that stops the file being read as a matrix raises LoadError.
Anything readable but wrong is left in place for checks.py to report.
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_LEVELS = tuple(str(n) for n in range(1, 9))
TASK_FIELDS = ("task_id", "title", "criteria", "weight", "band", "level")


class LoadError(ValueError):
    """The input cannot be read as an assessment matrix."""


@dataclass
class Criterion:
    id: str
    text: str
    outcome_id: str
    descriptors: dict[str, str]
    bands: list[str] | None = None  # None means every band in the unit


@dataclass
class Outcome:
    id: str
    title: str
    criteria: list[Criterion] = field(default_factory=list)


@dataclass
class Unit:
    code: str
    title: str
    level: str
    allowed_levels: list[str]
    bands: list[str]
    outcomes: list[Outcome]

    @property
    def criteria(self) -> list[Criterion]:
        return [c for outcome in self.outcomes for c in outcome.criteria]


@dataclass
class Task:
    id: str
    title: str = ""
    criteria: list[str] = field(default_factory=list)
    weight: float | None = None
    band: str = ""
    level: str = ""


@dataclass
class Matrix:
    unit: Unit
    tasks: list[Task]
    notes: list[str] = field(default_factory=list)


def load_matrix(unit_path: Path, tasks_path: Path | None = None) -> Matrix:
    """Load a unit, with tasks from a second file or from the unit file itself."""
    raw = _read_json(unit_path)
    if not isinstance(raw, dict):
        raise LoadError(f"{unit_path.name}: expected a JSON object at the top level")
    unit = parse_unit(raw, unit_path.name)

    if tasks_path is None:
        if "tasks" not in raw:
            raise LoadError(f"{unit_path.name}: no tasks file given and no 'tasks' list in the unit")
        tasks, notes = parse_tasks_json(raw["tasks"], unit_path.name)
        return Matrix(unit, tasks, notes)

    if "tasks" in raw:
        raise LoadError(f"{unit_path.name} already has a 'tasks' list; remove it or drop {tasks_path.name}")
    suffix = tasks_path.suffix.lower()
    if suffix == ".csv":
        tasks, notes = parse_tasks_csv(_read_text(tasks_path), tasks_path.name)
    elif suffix == ".json":
        raw_tasks = _read_json(tasks_path)
        if isinstance(raw_tasks, dict):
            if "tasks" not in raw_tasks:
                raise LoadError(f"{tasks_path.name}: expected a list of tasks or an object with 'tasks'")
            raw_tasks = raw_tasks["tasks"]
        tasks, notes = parse_tasks_json(raw_tasks, tasks_path.name)
    else:
        raise LoadError(f"{tasks_path.name}: tasks must be a .csv or .json file")
    return Matrix(unit, tasks, notes)


def parse_unit(raw: dict, source: str) -> Unit:
    bands = _string_list(raw.get("bands"), f"{source}: 'bands'")
    if not bands:
        raise LoadError(f"{source}: 'bands' must list at least one grading band")
    _reject_repeats(bands, f"{source}: band")

    allowed = raw.get("allowed_levels")
    if allowed is None:
        levels = list(DEFAULT_LEVELS)
    elif isinstance(allowed, list) and allowed:
        levels = [_scalar(v, f"{source}: 'allowed_levels'") for v in allowed]
    else:
        raise LoadError(f"{source}: 'allowed_levels' must be a non-empty list")

    raw_outcomes = raw.get("learning_outcomes")
    if not isinstance(raw_outcomes, list) or not raw_outcomes:
        raise LoadError(f"{source}: 'learning_outcomes' must be a non-empty list")

    outcomes = []
    for i, item in enumerate(raw_outcomes, 1):
        where = f"{source}: learning outcome {i}"
        if not isinstance(item, dict):
            raise LoadError(f"{where} must be an object")
        outcome = Outcome(_required(item, "id", where), _scalar(item.get("title"), where))
        raw_criteria = item.get("criteria")
        if not isinstance(raw_criteria, list) or not raw_criteria:
            raise LoadError(f"{where} ({outcome.id}): 'criteria' must be a non-empty list")
        for j, entry in enumerate(raw_criteria, 1):
            outcome.criteria.append(_criterion(entry, outcome.id, f"{where}, criterion {j}"))
        outcomes.append(outcome)

    unit = Unit(
        code=_required(raw, "unit_code", source),
        title=_scalar(raw.get("title"), f"{source}: 'title'"),
        level=_scalar(raw.get("level"), f"{source}: 'level'"),
        allowed_levels=levels,
        bands=bands,
        outcomes=outcomes,
    )
    _reject_repeats([o.id for o in outcomes] + [c.id for c in unit.criteria], f"{source}: ID")
    return unit


def _criterion(entry: object, outcome_id: str, where: str) -> Criterion:
    if not isinstance(entry, dict):
        raise LoadError(f"{where} must be an object")
    descriptors = entry.get("descriptors")
    if descriptors is None:
        descriptors = {}
    if not isinstance(descriptors, dict):
        raise LoadError(f"{where}: 'descriptors' must map each band to its text")
    bands = entry.get("bands")
    return Criterion(
        id=_required(entry, "id", where),
        text=_scalar(entry.get("text"), where),
        outcome_id=outcome_id,
        descriptors={k.strip(): _scalar(v, f"{where}, descriptor {k!r}") for k, v in descriptors.items()},
        bands=None if bands is None else _string_list(bands, f"{where}: 'bands'"),
    )


def parse_tasks_json(raw: object, source: str) -> tuple[list[Task], list[str]]:
    if not isinstance(raw, list):
        raise LoadError(f"{source}: tasks must be a list")
    tasks: list[Task] = []
    ignored: list[str] = []
    for i, item in enumerate(raw, 1):
        where = f"{source}: task {i}"
        if not isinstance(item, dict):
            raise LoadError(f"{where} must be an object")
        ignored += [k for k in item if k not in TASK_FIELDS and k not in ignored]
        tasks.append(
            Task(
                id=_required(item, "task_id", where),
                title=_scalar(item.get("title"), where),
                criteria=_string_list(item.get("criteria", []), f"{where}: 'criteria'"),
                weight=_weight(item.get("weight"), where),
                band=_scalar(item.get("band"), where),
                level=_scalar(item.get("level"), where),
            )
        )
    _reject_repeats([t.id for t in tasks], f"{source}: task ID")
    return tasks, _ignored_note(ignored, source)


def parse_tasks_csv(text: str, source: str) -> tuple[list[Task], list[str]]:
    """Read tasks from CSV. Rows that share a task_id are joined into one task."""
    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    by_id: dict[str, Task] = {}
    try:
        header = [(name or "").strip().lower() for name in reader.fieldnames or []]
        for needed in ("task_id", "criteria"):
            if needed not in header:
                raise LoadError(f"{source}: missing column '{needed}'")
        _reject_repeats([h for h in header if h], f"{source}: column")
        reader.fieldnames = header

        for row in reader:
            where = f"{source}: line {reader.line_num}"
            if None in row:
                raise LoadError(f"{where} has more cells than the header; quote any cell that contains a comma")
            cells = {k: (v or "").strip() for k, v in row.items()}
            if not any(cells.values()):
                continue
            new = Task(
                id=_required(cells, "task_id", where),
                title=cells.get("title", ""),
                criteria=[c.strip() for c in re.split(r"[;,\n]", cells["criteria"]) if c.strip()],
                weight=_weight(cells.get("weight"), where),
                band=cells.get("band", ""),
                level=cells.get("level", ""),
            )
            if new.id in by_id:
                _join(by_id[new.id], new, where)
            else:
                by_id[new.id] = new
    except csv.Error as exc:
        raise LoadError(f"{source}: line {reader.line_num}: {exc}") from exc
    ignored = [h for h in header if h and h not in TASK_FIELDS]
    return list(by_id.values()), _ignored_note(ignored, source)


def _join(task: Task, extra: Task, where: str) -> None:
    for name in ("title", "weight", "band", "level"):
        old, new = getattr(task, name), getattr(extra, name)
        if new in ("", None):
            continue
        if old not in ("", None) and old != new:
            raise LoadError(f"{where}: task {task.id} has two values for '{name}': {old} and {new}")
        setattr(task, name, new)
    task.criteria += extra.criteria


def _ignored_note(names: list[str], source: str) -> list[str]:
    return [f"{source}: ignored unknown task fields: {', '.join(names)}"] if names else []


def _weight(value: object, where: str) -> float | None:
    if value is None or value == "":
        return None
    problem = LoadError(f"{where}: weight must be a number of 0 or more, got {value!r}")
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise problem
    try:
        number = float(value.strip().removesuffix("%")) if isinstance(value, str) else float(value)
    except (ValueError, OverflowError):
        raise problem from None
    if not math.isfinite(number) or number < 0:
        raise problem
    return number


def _scalar(value: object, where: str) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        raise LoadError(f"{where}: expected a single value, got a {type(value).__name__}")
    return str(value).strip()


def _required(item: dict, key: str, where: str) -> str:
    value = _scalar(item.get(key), f"{where}: '{key}'")
    if not value:
        raise LoadError(f"{where}: '{key}' is missing or empty")
    return value


def _string_list(value: object, where: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
        raise LoadError(f"{where} must be a list of non-empty strings")
    return [v.strip() for v in value]


def _reject_repeats(values: list[str], what: str) -> None:
    seen = set()
    for value in values:
        if value in seen:
            raise LoadError(f"{what} '{value}' appears more than once")
        seen.add(value)


def _read_text(path: Path) -> str:
    try:
        # utf-8-sig also accepts the byte order mark that Excel writes.
        return path.read_bytes().decode("utf-8-sig")
    except OSError as exc:
        raise LoadError(f"cannot read {path}: {exc.strerror or exc}") from exc
    except UnicodeDecodeError as exc:
        raise LoadError(f"{path.name} is not UTF-8; in Excel, save it as 'CSV UTF-8'") from exc


def _read_json(path: Path) -> object:
    try:
        return json.loads(_read_text(path), object_pairs_hook=lambda pairs: _object(pairs, path.name))
    except json.JSONDecodeError as exc:
        raise LoadError(f"{path.name} is not valid JSON: line {exc.lineno}: {exc.msg}") from exc
    except RecursionError as exc:
        raise LoadError(f"{path.name} is nested too deeply") from exc


def _object(pairs: list[tuple[str, object]], source: str) -> dict:
    # json.loads keeps only the last of two equal keys, which would hide a descriptor.
    _reject_repeats([key for key, _ in pairs], f"{source}: key")
    return dict(pairs)
