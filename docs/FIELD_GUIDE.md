# Field guide

This is for someone who has to run, change or explain this repository. [HOW_IT_WORKS.md](HOW_IT_WORKS.md) lists the rules. This guide follows the code and gives the reasons behind it.

## What it does and why

An assessment matrix links each criterion in a unit to the tasks that assess it. It is usually kept in a spreadsheet and edited by several people. Tasks get renamed, criteria get renumbered, and the gaps often turn up after learners have started the work.

This tool does the mechanical part of the check. It reads the unit and the tasks, lists what doesn't line up, and writes a coverage table that can go into a planning meeting. A person still has to judge whether the tasks are any good.

## Files

| File | Main functions | Job |
| --- | --- | --- |
| `rubric_validator/__main__.py` | none | Lets `python -m rubric_validator` call `cli.main()` |
| `rubric_validator/cli.py` | `main()`, `build_parser()` | Options, output, exit codes |
| `rubric_validator/loader.py` | `load_matrix()`, `parse_unit()`, `parse_tasks_csv()`, `parse_tasks_json()` | Turns files into `Unit`, `Criterion` and `Task` objects |
| `rubric_validator/checks.py` | `run_checks()`, `coverage()`, `weight_shares()`, six `check_` functions | Finds faults |
| `rubric_validator/report.py` | `summarise()`, `to_markdown()`, `to_text()` | Builds the output |

The tests follow the same split: `tests/test_loader.py`, `tests/test_checks.py` and `tests/test_cli.py`. `tests/conftest.py` holds a small clean unit, and most tests break one thing in it.

## Walkthrough of one run

Take the command that made the sample report:

```bash
python -m rubric_validator examples/sample_unit.json examples/sample_tasks.csv --out examples/coverage_report.md
```

1. `main()` reads the options. It refuses to go on if `--out` is one of the input files.
2. `load_matrix()` reads the unit through `_read_json()` and `parse_unit()`. A repeated JSON key is refused here, because Python would otherwise keep the last one and drop the first without a word.
3. The tasks file ends in `.csv`, so `parse_tasks_csv()` reads it. Rows with the same task ID are joined by `_join()`. The result is a `Matrix` with a unit, a task list and any notes.
4. `run_checks()` calls the six check functions. Each returns a list of `Finding` objects with a check name, a severity, the ID at fault and a message. Errors are sorted to the top.
5. `summarise()` puts the coverage, totals and findings into one dictionary.
6. `to_markdown()` turns that dictionary into the report file, and `to_text()` prints the short version. With `--json`, the dictionary itself is printed.
7. The sample has errors, so `main()` returns 1.

Any `LoadError` on the way ends the run with a single line on stderr and exit code 2.

## Reading the result

Fix orphan references first. A mistyped ID gives two errors, one for the orphan and one for the criterion that lost its task, and correcting it clears both. The same goes for a misspelt band, which shows up as an invalid band and a missing descriptor.

Then look at the warnings. A core skill may belong in four tasks. If so, raise `--max-tasks` for that unit and move on.

## Adapting it

**Other grading schemes.** Change `bands` in the unit file. `["Pass", "Fail"]` and `["1", "2", "3", "4"]` both work, as long as they are text. For a criterion graded only at some bands, add a list to it:

```json
{ "id": "AC1.1", "text": "Works safely", "bands": ["Pass"], "descriptors": { "Pass": "Follows the safety sheet." } }
```

**Other level systems.** Add `"allowed_levels": ["Year 1", "Year 2"]` to the unit.

**Other column names.** The names are fixed in `TASK_FIELDS` in `loader.py`. Renaming the header row in the spreadsheet is easier than changing the code.

**A new task field.** Add it to `TASK_FIELDS` and the `Task` class, then set it in both `parse_tasks_csv()` and `parse_tasks_json()`. Add its name to the tuple in `_join()` too, or joined rows will lose it.

**A new check.** Write a function in `checks.py` that takes a `Matrix` and returns a list of `Finding` objects, then add it to `run_checks()`. The reports pick it up without changes. This one would flag tasks with no title:

```python
def check_titles(matrix: Matrix) -> list[Finding]:
    return [Finding("missing-title", WARNING, t.id, "The task has no title.") for t in matrix.tasks if not t.title]
```

**Use in a build.** The exit code is enough for most CI systems. Add `--strict` if warnings should fail the build too.

## Tests

```bash
python -m pip install pytest
python -m pytest
```

If you change the report layout or the sample files, `test_sample_report_is_current` will fail. Run the walkthrough command again and check the diff before you commit it.

## Limitations

- **It trusts the mapping.** If a task claims AC2.1 and never touches it, the tool reports AC2.1 as covered.
- **It doesn't read the wording.** A descriptor that says "to be written" counts as present.
- **Weight shares are estimates.** The equal split ignores marks per criterion, because the input has nowhere to record them.
- **One unit at a time.** It can't check a whole programme or compare units.
- **No spreadsheets or documents.** Export to CSV first.
- **Wide reports are awkward.** Each task is a column, so a unit with twenty tasks makes a table that is hard to read.
- **Tested on Linux only**, and only on made-up data. See the [build log](BUILD_LOG.md).
