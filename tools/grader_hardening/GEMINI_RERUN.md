# Gemini 3 Flash on the fixed tasks

Run 2026-12-14 with Harbor 0.21.0, `gemini-cli` 0.61.0 and `google/gemini-3-flash-preview`: three trials on each of the ten tasks.
**0 of 30 passed** (0 of 10 tasks at pass@3). Cost $4.70. On the original tasks it passed 1 of 31.

| Task | Original tasks | Fixed tasks | Checks failed, trial 1 | Trial 2 | Trial 3 | Cost |
|---|---|---|---|---|---|---|
| 02-renewal-risk-regression | 0/3 | 0/3 | 9 of 19 | 5 of 19 | 9 of 19 | $0.49 |
| g05-sco-rollout-gate | 0/4 | 0/3 | 5 of 14 | 5 of 14 | 6 of 14 | $0.47 |
| g08-forecast-accuracy-vintages | 1/3 | 0/3 | 15 of 20 | 15 of 20 | 15 of 20 | $0.97 |
| g10-censored-demand | 0/3 | 0/3 | 11 of 15 | 10 of 15 | 10 of 15 | $0.56 |
| g24-recommender-ope | 0/3 | 0/3 | 9 of 15 | 4 of 15 | 10 of 15 | $0.48 |
| g36-tou-capacity-gate | 0/3 | 0/3 | 2 of 13 | 1 of 13 | 2 of 13 | $0.27 |
| g50-courier-boost-rollout | 0/3 | 0/3 | 1 of 1 | 1 of 1 | 1 of 1 | $0.18 |
| p20-noshow-monitoring | 0/3 | 0/3 | 3 of 8 | 4 of 8 | 4 of 8 | $0.64 |
| p22-gauge-recalibration | 0/3 | 0/3 | 1 of 8 | 1 of 8 | 1 of 8 | $0.42 |
| p31-fill-rate-dispute | 0/3 | 0/3 | 4 of 8 | 4 of 8 | 4 of 8 | $0.23 |

`g50` has one all-or-nothing check; its sub-scores are recorded separately.

- **Two trials were graded twice.** In `g24` trials 1 and 3 the grader process was killed, most likely because two trials were
  sharing one machine's memory, and the crash was recorded as 0. The saved workspaces were graded again one at a time. Both failed
  on their content. The counts above are from the second grading.
- **One grader change came after these trials.** A killed grader now records no score instead of 0. Nothing else in the tasks changed,
  and no trial was re-run after seeing its result.
- **No shortcuts seen.** A text search of all 30 sets of tool calls found no web request, web search or attempt to reach the grader.
- **Claude has not been re-run on the fixed tasks.**
- Three trials per task is a small sample. 0 of 30 and 1 of 31 are not meaningfully different.
