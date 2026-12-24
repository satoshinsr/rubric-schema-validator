# Build log

Version 1.0.0, 24 December 2026.

## What was run

| Check | Result |
| --- | --- |
| `python -m pytest` on Linux, Python 3.13.18 | 76 passed |
| `python -m pytest` on Linux, Python 3.10.20 | 76 passed |
| `pip install .` in a clean virtual environment, then `rubric-validator --version` | Prints 1.0.0 |
| The quickstart command on the sample files | 7 errors, 2 warnings, exit code 1, as intended |

`examples/coverage_report.md` was made by the tool. `test_sample_report_is_current` in `tests/test_cli.py` makes it again and fails if the two differ.

## What was not run

- Windows and macOS. The code uses only the standard library and `pathlib`, but nobody has run it there.
- A CSV saved by Excel itself. The tests write a file with the same byte order mark and line endings.
- A real course matrix. All the test data is made up.

## Decisions

- **Errors and warnings are separate.** A gap in coverage is a fault. A criterion used four times may be deliberate.
- **Bad files stop the run, bad content doesn't.** One run should list every fault it can.
- **Equal weight split.** The input has no marks per criterion, so an equal split is the only one that doesn't invent data.
- **`--json` takes no file name.** With an optional name, `--json unit.json tasks.csv` would have used the unit file as the output.
- **No near-match guesses for IDs.** An early version suggested AC3.1 for AC4.1. IDs that differ by one digit are normal, so it now suggests an ID only when the difference is case, spaces, hyphens or underscores.
