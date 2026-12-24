"""Turn a Matrix and its Findings into Markdown, JSON or console text."""

from __future__ import annotations

import html
import re

from .checks import ERROR, WARNING, Finding, coverage, weight_shares
from .loader import Matrix


def summarise(matrix: Matrix, findings: list[Finding], max_tasks: int, max_weight: float) -> dict:
    """Build the JSON summary. The Markdown and console output use the same data."""
    covered = coverage(matrix)
    shares = weight_shares(matrix)
    unit = matrix.unit
    return {
        "unit": {"code": unit.code, "title": unit.title, "level": unit.level or None, "bands": unit.bands},
        "limits": {"max_tasks": max_tasks, "max_weight": max_weight},
        "totals": {
            "outcomes": len(unit.outcomes),
            "criteria": len(covered),
            "criteria_covered": sum(1 for ids in covered.values() if ids),
            "tasks": len(matrix.tasks),
            "errors": sum(f.severity == ERROR for f in findings),
            "warnings": sum(f.severity == WARNING for f in findings),
        },
        "coverage": [
            {
                "criterion": c.id,
                "outcome": c.outcome_id,
                "text": c.text,
                "tasks": covered[c.id],
                "weight_share": None if shares is None else round(shares[c.id], 1),
            }
            for c in unit.criteria
        ],
        "tasks": [
            {"id": t.id, "title": t.title, "weight": t.weight, "band": t.band or None, "level": t.level or None}
            for t in matrix.tasks
        ],
        "findings": [
            {"check": f.check, "severity": f.severity, "ref": f.ref, "message": f.message} for f in findings
        ],
    }


def to_markdown(summary: dict) -> str:
    unit, totals, limits = summary["unit"], summary["totals"], summary["limits"]
    weighted = any(row["weight_share"] is not None for row in summary["coverage"])
    task_ids = [t["id"] for t in summary["tasks"]]

    lines = [f"# Coverage report: {_cell(unit['code'])}", ""]
    if unit["title"]:
        lines += [_cell(unit["title"]), ""]
    lines += _table(
        ["Item", "Value"],
        [
            ["Criteria covered", f"{totals['criteria_covered']} of {totals['criteria']}"],
            ["Learning outcomes", totals["outcomes"]],
            ["Tasks", totals["tasks"]],
            ["Errors", totals["errors"]],
            ["Warnings", totals["warnings"]],
            ["Task limit per criterion", limits["max_tasks"]],
            ["Weight limit per criterion", f"{limits['max_weight']:g}%" if weighted else "not checked"],
        ],
    )

    lines += ["", "## Coverage matrix", ""]
    header = ["Outcome", "Criterion", *task_ids, "Tasks"] + (["Weight share"] if weighted else [])
    rows = []
    for row in summary["coverage"]:
        marks = ["X" if task_id in row["tasks"] else "" for task_id in task_ids]
        share = [f"{row['weight_share']:.1f}%"] if weighted else []
        rows.append([row["outcome"], row["criterion"], *marks, len(row["tasks"]), *share])
    lines += _table(header, rows)

    for severity, heading in ((ERROR, "Errors"), (WARNING, "Warnings")):
        lines += ["", f"## {heading}", ""]
        rows = [[f["check"], f["ref"], f["message"]] for f in summary["findings"] if f["severity"] == severity]
        lines += _table(["Check", "Where", "Detail"], rows) if rows else ["None."]

    lines += ["", "## Criteria", ""]
    lines += _table(["Criterion", "Text"], [[r["criterion"], r["text"]] for r in summary["coverage"]])

    lines += ["", "## Tasks", ""]
    if summary["tasks"]:
        lines += _table(
            ["Task", "Title", "Weight", "Band", "Level"],
            [
                [t["id"], t["title"], "" if t["weight"] is None else f"{t['weight']:g}", t["band"] or "", t["level"] or ""]
                for t in summary["tasks"]
            ],
        )
    else:
        lines.append("None.")
    return "\n".join(lines) + "\n"


def to_text(summary: dict) -> str:
    unit, totals = summary["unit"], summary["totals"]
    lines = [f"{unit['code']}: {totals['criteria_covered']} of {totals['criteria']} criteria covered by {totals['tasks']} tasks"]
    lines += [f"{f['severity'].upper():<8}{f['check']:<22}{f['ref']}: {f['message']}" for f in summary["findings"]]
    lines.append(f"{totals['errors']} errors, {totals['warnings']} warnings")
    return "\n".join(lines)


def _table(header: list, rows: list[list]) -> list[str]:
    def line(cells: list) -> str:
        return "| " + " | ".join(_cell(c) for c in cells) + " |"

    return [line(header), "|" + " --- |" * len(header), *(line(r) for r in rows)]


def _cell(value: object) -> str:
    """Keep text from the input files from being read as table, link or HTML markup."""
    text = html.escape(" ".join(str(value).split()), quote=False)
    return re.sub(r"([\\|`*_\[\]])", r"\\\1", text)
