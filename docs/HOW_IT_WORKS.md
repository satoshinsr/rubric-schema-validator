# How it works

A short reference to the rules. The [field guide](FIELD_GUIDE.md) explains the code.

## Reading the files

A file that can't be read as a matrix stops the run with exit code 2 and one message. Examples are broken JSON, a missing `criteria` column, two criteria with the same ID, or a weight that isn't a number. A file that can be read but has faults in it goes on to the checks.

- IDs are compared exactly, after spaces at either end are removed. `ac1.1` doesn't match `AC1.1`, but the error message suggests it.
- Criteria in a CSV cell can be separated by semicolons, commas or line breaks. A cell with commas has to be quoted.
- CSV rows with the same `task_id` become one task. A later row may leave the title, weight, band or level blank. If it gives a different value, the run stops.
- A weight may end in `%`.
- Unknown task columns are ignored, with a note on stderr, so a typo such as `wieght` doesn't go unseen.
- Unknown keys in the unit file are ignored without a note.

## Coverage

A criterion is covered when at least one task lists its ID. Listing it twice in one task counts once and gives a `repeated-reference` warning.

An outcome is reported as unmapped only when none of its criteria are covered. Its criteria are listed as well.

## Weight share

A task's weight is split equally between the distinct IDs it lists, then divided by the total weight of all tasks. In the sample, AC1.1 is in four tasks:

| Task | Weight | Criteria listed | AC1.1 gets |
| --- | --- | --- | --- |
| T1 | 20 | 1 | 20 |
| T2 | 20 | 2 | 10 |
| T3 | 30 | 3 | 10 |
| T4 | 20 | 3 | 6.67 |

That is 46.67 out of 100, which the report rounds to 46.7%.

T4 lists AC4.1, which doesn't exist. It still takes a third of that task's weight, so the share column adds up to less than 100 until the reference is fixed.

If only some tasks have weights, the shares are left out and each task without one gets a warning. If none have weights, the check is off and the report says so.

Both limits are inclusive: with `--max-tasks 3`, three tasks pass and four give a warning.

## Bands and levels

Every criterion needs text for every band in the unit's `bands` list. A criterion that is only graded at some bands can have its own shorter `bands` list. A task's band is optional, and is checked against the unit's list.

Levels are compared as text, so `3` and `"3"` are equal. The allowed levels are 1 to 8 unless the unit has an `allowed_levels` list. If the unit and a task both have a level, they must match.

## Output

The console text, the Markdown report and the JSON summary all come from the same dictionary, built by `summarise()`. Findings are listed with errors first. No report has a date in it, so the same input gives the same file and a diff shows only real changes.
