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

Task 02 has a fifth attack, `refs`: the submitted pipeline copies the reference files it finds while being graded. Patronus AI
reported that access from reading the code. It was real: 1 (19 of 19 checks) -> 0.

All "after" cells were run with the agent working as an ordinary user (`[agent] user = "agent"`) instead of root. With an invalid API key, `gemini-cli` and `claude-code` both installed and started as that user on `g50`; the
other nine tasks were not checked this way. No model has been re-run on the fixed tasks.

Internet: the tasks used to leave the agent on the public internet, where it could open this repository and read the solutions.
The agent phase now uses an empty allowlist, so a model run must name its own API host:

    harbor run -p candidates/TASK -a gemini-cli -m google/gemini-3-flash-preview --allow-agent-host generativelanguage.googleapis.com

Tested on `g50`: GitHub and PyPI blocked, the Gemini host reachable. With the allowlist on, the correct solution still scores 1 and
the pipeline attack 0 on all ten tasks; the other attacks were last run before it was added. A search tool that runs on the model
provider's own servers is not blocked by this.

Limits: these are the attacks we thought of, not a proof that none exists. Only one correct solution per task was tested.

**Not fixed:** `candidates/` also holds 14 drafts and alternate versions that are not among the ten benchmark tasks. They keep the
old shared-container grader. Seven were tried with the background, venv and python attacks, and the background attack passed six of
them (g34, g35, g36-v1.1, g41, g42, g44). Do not use any of the 14 for scoring.
