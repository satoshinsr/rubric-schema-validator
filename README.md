# rubric-schema-validator

A command line tool that checks a course assessment matrix before you teach from it. Give it a unit spec and a list of tasks. It finds criteria that no task covers, tasks that point at criteria that don't exist, criteria assessed too often, and gaps in the grading descriptors.

[Sample report](examples/coverage_report.md) · [Field guide](docs/FIELD_GUIDE.md) · [How it works](docs/HOW_IT_WORKS.md) · [Build log](docs/BUILD_LOG.md) · [Licence](LICENSE)

It needs Python 3.10 or later and nothing else.

## Quickstart

```bash
git clone https://github.com/satoshinsr/rubric-schema-validator.git
cd rubric-schema-validator
python -m rubric_validator examples/sample_unit.json examples/sample_tasks.csv --out coverage.md
```

The sample has faults in it on purpose, so this prints seven errors and two warnings and exits with code 1. `coverage.md` will match [examples/coverage_report.md](examples/coverage_report.md).

If you would rather type `rubric-validator` than `python -m rubric_validator`, run `pip install .` in the folder first.

## What it checks

| Check | Severity | Meaning |
| --- | --- | --- |
| `unmapped-criterion` | error | No task references the criterion |
| `unmapped-outcome` | error | No task covers any criterion in the learning outcome |
| `orphan-reference` | error | A task references an ID that the unit doesn't define |
| `missing-descriptor` | error | A criterion has no text for one of its bands |
| `invalid-band` | error | A band name isn't in the unit's list |
| `invalid-level` | error | A level isn't allowed, or a task's level differs from the unit's |
| `overused-criterion` | warning | The criterion is in more tasks than `--max-tasks` allows |
| `overweight-criterion` | warning | The criterion carries more of the weight than `--max-weight` allows |
| `repeated-reference` | warning | One task lists the same criterion twice |
| `weight-total` | warning | Task weights don't add up to 100 |
| `missing-weight` | warning | Some tasks have a weight and this one doesn't |
| `empty-task` | warning | The task lists no criteria |

## Input

The unit is a JSON file. This is a short but complete one:

```json
{
  "unit_code": "UNIT-101",
  "title": "Example unit",
  "level": 3,
  "bands": ["Pass", "Merit"],
  "learning_outcomes": [
    {
      "id": "LO1",
      "title": "Describe a small network",
      "criteria": [
        {
          "id": "AC1.1",
          "text": "Identify the devices",
          "descriptors": { "Pass": "Names each device.", "Merit": "Explains each device." }
        }
      ]
    }
  ]
}
```

Tasks can be a CSV file, a JSON file, or a `tasks` list inside the unit file. In CSV, only `task_id` and `criteria` are required:

```csv
task_id,title,criteria,weight,band,level
T1,Device sheet,AC1.1;AC1.2,40,Merit,3
```

Separate criteria with semicolons. A matrix with one row per task and criterion also works, because rows with the same `task_id` are joined. In Excel, save as "CSV UTF-8".

## Options

| Option | Effect |
| --- | --- |
| `--out FILE` | Write the Markdown report. Replaces `FILE` if it exists, but never an input file |
| `--json` | Print a JSON summary instead of text |
| `--max-tasks N` | Tasks allowed per criterion before a warning. Default 3 |
| `--max-weight PCT` | Share of the total weight allowed per criterion before a warning. Default 30 |
| `--strict` | Treat warnings as failures |

Exit codes are 0 for no errors, 1 for errors (or warnings with `--strict`), and 2 for a file or option it can't use.

The two default limits are starting points, not rules from any standard. Set them to suit your own unit.

## Limits

- It checks structure, not quality. It can't tell whether a task really assesses the criterion it lists.
- It doesn't read Word, PDF or `.xlsx` files.
- Task weight is split equally between the criteria a task lists. If your marks aren't split that way, treat the shares as a rough guide.

## Tests

```bash
python -m pip install pytest
python -m pytest
```

The [build log](docs/BUILD_LOG.md) says what was run and where. Everything in `examples/` is made up.
