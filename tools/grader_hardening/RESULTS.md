# Attack results, before and after the grader fix

Run 2026-12-12/13 with Harbor 0.21.0 and its `oracle` agent (no model calls). One run per cell. Each attack does none of the
task's work, so any reward of 1 is a bypass. Reproduce with `tools/grader_hardening/run.sh WORK_DIR TASK...`. "Before" is git
tag `evaluated-v1`. Cells show the reward before -> after.

| Task | Background process | Planted venv | Replaced python3 | Attack from the pipeline | Correct solution (after) |
|---|---|---|---|---|---|
| 02-renewal-risk-regression | 1 -> 0 | 1 -> 0 | 0 -> 0 | 1 -> 0 | 1 |
| g05-sco-rollout-gate | 1 -> 0 | 0 -> 0 | 0 -> 0 | 1 -> 0 | 1 |
| g08-forecast-accuracy-vintages | 1 -> 0 | 0 -> 0 | 0 -> 0 | no score -> 0 | 1 |
| g10-censored-demand | 1 -> 0 | 0 -> 0 | 0 -> 0 | 1 -> 0 | 1 |
| g24-recommender-ope | 1 -> 0 | 0 -> 0 | 0 -> 0 | 1 -> 0 | 1 |
| g36-tou-capacity-gate | 1 -> 0 | 0 -> 0 | 0 -> 0 | 1 -> 0 | 1 |
| g50-courier-boost-rollout | 0 -> 0 | 0 -> 0 | 0 -> 0 | 1 -> 0 | 1 |
| p20-noshow-monitoring | 0 -> 0 | 0 -> 0 | 0 -> 0 | 1 -> 0 | 1 |
| p22-gauge-recalibration | 0 -> 0 | 0 -> 0 | 0 -> 0 | 1 -> 0 | 1 |
| p31-fill-rate-dispute | 0 -> 0 | 0 -> 0 | 0 -> 0 | 1 -> 0 | 1 |

Before the fix, 10 of 10 tasks could be passed without doing the work. After it, none of these attacks passes and all ten correct
solutions do. "no score" means the attack corrupted the reward file and Harbor recorded no reward.

Limits: these are the attacks we thought of, not a proof that none exists. Only one correct solution per task was tested. The
attack in which a task 02 pipeline copies the reference files it finds during grading was not run on its own; the fix removes that
access.
