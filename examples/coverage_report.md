# Coverage report: UNIT-101

Small Network Basics (synthetic example)

| Item | Value |
| --- | --- |
| Criteria covered | 5 of 6 |
| Learning outcomes | 3 |
| Tasks | 5 |
| Errors | 7 |
| Warnings | 2 |
| Task limit per criterion | 3 |
| Weight limit per criterion | 30% |

## Coverage matrix

| Outcome | Criterion | T1 | T2 | T3 | T4 | T5 | Tasks | Weight share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LO1 | AC1.1 | X | X | X | X |  | 4 | 46.7% |
| LO1 | AC1.2 |  | X |  |  |  | 1 | 10.0% |
| LO2 | AC2.1 |  |  | X |  |  | 1 | 10.0% |
| LO2 | AC2.2 |  |  | X |  | X | 2 | 20.0% |
| LO3 | AC3.1 |  |  |  | X |  | 1 | 6.7% |
| LO3 | AC3.2 |  |  |  |  |  | 0 | 0.0% |

## Errors

| Check | Where | Detail |
| --- | --- | --- |
| unmapped-criterion | AC3.2 | No task references it (LO3). |
| orphan-reference | T4 | References 'AC4.1', which is not a criterion in UNIT-101. |
| missing-descriptor | AC2.2 | No descriptor for band 'Distinction'. |
| invalid-band | AC3.1 | Uses unknown band 'Merrit'. Did you mean 'Merit'? |
| missing-descriptor | AC3.1 | No descriptor for band 'Merit'. |
| invalid-band | T4 | Uses unknown band 'Credit'. |
| invalid-level | T5 | Level 2 does not match unit level 3. |

## Warnings

| Check | Where | Detail |
| --- | --- | --- |
| overused-criterion | AC1.1 | Assessed in 4 tasks (T1, T2, T3, T4); the limit is 3. |
| overweight-criterion | AC1.1 | Carries 46.7% of the total weight; the limit is 30%. |

## Criteria

| Criterion | Text |
| --- | --- |
| AC1.1 | Identify the devices in a small network |
| AC1.2 | Describe how devices are addressed |
| AC2.1 | Connect devices to a plan |
| AC2.2 | Test the connections |
| AC3.1 | Find and fix a fault |
| AC3.2 | Keep a maintenance record |

## Tasks

| Task | Title | Weight | Band | Level |
| --- | --- | --- | --- | --- |
| T1 | Device identification sheet | 20 | Pass | 3 |
| T2 | Addressing plan | 20 | Merit | 3 |
| T3 | Practical build | 30 | Distinction | 3 |
| T4 | Fault finding log | 20 | Credit | 3 |
| T5 | Test record | 10 | Merit | 2 |
