"""The checks. Each one takes a Matrix and returns a list of Findings."""

from __future__ import annotations

import difflib
import re
from collections import Counter
from dataclasses import dataclass

from .loader import Matrix

ERROR = "error"
WARNING = "warning"
DEFAULT_MAX_TASKS = 3
DEFAULT_MAX_WEIGHT = 30.0


@dataclass(frozen=True)
class Finding:
    check: str
    severity: str
    ref: str
    message: str


def run_checks(
    matrix: Matrix,
    max_tasks: int = DEFAULT_MAX_TASKS,
    max_weight: float = DEFAULT_MAX_WEIGHT,
) -> list[Finding]:
    findings = [
        *check_unmapped(matrix),
        *check_orphans(matrix),
        *check_overuse(matrix, max_tasks),
        *check_weighting(matrix, max_weight),
        *check_descriptors(matrix),
        *check_levels_and_bands(matrix),
    ]
    return sorted(findings, key=lambda f: f.severity != ERROR)  # stable: errors first


def coverage(matrix: Matrix) -> dict[str, list[str]]:
    """Map each criterion ID to the IDs of the tasks that reference it."""
    return {c.id: [t.id for t in matrix.tasks if c.id in t.criteria] for c in matrix.unit.criteria}


def weight_shares(matrix: Matrix) -> dict[str, float] | None:
    """Percentage of total task weight carried by each criterion.

    A task's weight is split equally between the distinct IDs it lists.
    Returns None unless every task has a weight and the total is above zero.
    """
    weights = [t.weight for t in matrix.tasks]
    if not weights or None in weights or sum(weights) <= 0:
        return None
    total = sum(weights)
    shares = {c.id: 0.0 for c in matrix.unit.criteria}
    for task in matrix.tasks:
        refs = set(task.criteria)
        for ref in refs & shares.keys():
            shares[ref] += 100 * task.weight / total / len(refs)
    return shares


def check_unmapped(matrix: Matrix) -> list[Finding]:
    covered = coverage(matrix)
    findings = []
    for outcome in matrix.unit.outcomes:
        if not any(covered[c.id] for c in outcome.criteria):
            findings.append(
                Finding("unmapped-outcome", ERROR, outcome.id, "No task covers any criterion in this outcome.")
            )
        for criterion in outcome.criteria:
            if not covered[criterion.id]:
                findings.append(
                    Finding("unmapped-criterion", ERROR, criterion.id, f"No task references it ({outcome.id}).")
                )
    return findings


def check_orphans(matrix: Matrix) -> list[Finding]:
    known = {c.id: c for c in matrix.unit.criteria}
    outcomes = {o.id for o in matrix.unit.outcomes}
    findings = []
    for task in matrix.tasks:
        if not task.criteria:
            findings.append(Finding("empty-task", WARNING, task.id, "The task lists no criteria."))
        for ref in dict.fromkeys(task.criteria):
            if ref in known:
                continue
            message = f"References '{ref}', which is not a criterion in {matrix.unit.code}."
            if ref in outcomes:
                message += " It is a learning outcome; list its criteria instead."
            else:
                # IDs differ by one digit all the time, so only offer a spelling variant.
                same = [k for k in known if _fold_id(k) == _fold_id(ref)]
                message += f" Did you mean '{same[0]}'?" if same else ""
            findings.append(Finding("orphan-reference", ERROR, task.id, message))
    return findings


def check_overuse(matrix: Matrix, max_tasks: int) -> list[Finding]:
    findings = []
    for criterion_id, task_ids in coverage(matrix).items():
        if len(task_ids) > max_tasks:
            findings.append(
                Finding(
                    "overused-criterion",
                    WARNING,
                    criterion_id,
                    f"Assessed in {len(task_ids)} tasks ({', '.join(task_ids)}); the limit is {max_tasks}.",
                )
            )
    for task in matrix.tasks:
        for ref, count in Counter(task.criteria).items():
            if count > 1:
                findings.append(
                    Finding("repeated-reference", WARNING, task.id, f"Lists '{ref}' {count} times.")
                )
    return findings


def check_weighting(matrix: Matrix, max_weight: float) -> list[Finding]:
    weighted = [t for t in matrix.tasks if t.weight is not None]
    if not weighted:
        return []
    findings = [
        Finding("missing-weight", WARNING, t.id, "No weight given, so criterion shares were not checked.")
        for t in matrix.tasks
        if t.weight is None
    ]
    if findings:
        return findings
    total = sum(t.weight for t in weighted)
    if abs(total - 100) > 0.05:
        findings.append(
            Finding("weight-total", WARNING, matrix.unit.code, f"Task weights add up to {total:g}, not 100.")
        )
    for criterion_id, share in (weight_shares(matrix) or {}).items():
        if share > max_weight + 1e-9:
            findings.append(
                Finding(
                    "overweight-criterion",
                    WARNING,
                    criterion_id,
                    f"Carries {share:.1f}% of the total weight; the limit is {max_weight:g}%.",
                )
            )
    return findings


def check_descriptors(matrix: Matrix) -> list[Finding]:
    bands = matrix.unit.bands
    findings = []
    for criterion in matrix.unit.criteria:
        expected = bands if criterion.bands is None else criterion.bands
        named = dict.fromkeys([*(criterion.bands or []), *criterion.descriptors])
        for band in named:
            if band not in bands:
                findings.append(
                    Finding("invalid-band", ERROR, criterion.id, f"Uses unknown band '{band}'.{_suggest(band, bands)}")
                )
        for band in expected:
            if band in bands and not criterion.descriptors.get(band):
                findings.append(
                    Finding("missing-descriptor", ERROR, criterion.id, f"No descriptor for band '{band}'.")
                )
    return findings


def check_levels_and_bands(matrix: Matrix) -> list[Finding]:
    unit = matrix.unit
    allowed = ", ".join(unit.allowed_levels)
    findings = []
    if unit.level and unit.level not in unit.allowed_levels:
        findings.append(
            Finding("invalid-level", ERROR, unit.code, f"Unit level '{unit.level}' is not one of: {allowed}.")
        )
    for task in matrix.tasks:
        if task.band and task.band not in unit.bands:
            findings.append(
                Finding("invalid-band", ERROR, task.id, f"Uses unknown band '{task.band}'.{_suggest(task.band, unit.bands)}")
            )
        if not task.level:
            continue
        if task.level not in unit.allowed_levels:
            findings.append(
                Finding("invalid-level", ERROR, task.id, f"Level '{task.level}' is not one of: {allowed}.")
            )
        elif unit.level and task.level != unit.level:
            findings.append(
                Finding("invalid-level", ERROR, task.id, f"Level {task.level} does not match unit level {unit.level}.")
            )
    return findings


def _fold_id(value: str) -> str:
    return re.sub(r"[\s_-]+", "", value).casefold()


def _suggest(value: str, options: list[str]) -> str:
    by_folded = {o.casefold(): o for o in options}
    close = difflib.get_close_matches(value.casefold(), by_folded, n=1, cutoff=0.8)
    return f" Did you mean '{by_folded[close[0]]}'?" if close else ""
