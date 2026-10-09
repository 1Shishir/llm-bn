# Offline re-grading of stored trajectories with grader artifacts fixed

Date: 2026-10-07. Scope: τ²-bench primary runs (gemma4:31b and gpt-oss:20b; 873 gradeable sims after de-duplicating copies). Scripts: `regrade_tau2.py`, `regrade_stop.py`. No agent was re-run.

## What could and could not be re-graded
| benchmark | status | why |
|---|---|---|
| τ²-bench | **done** (two fixes below) | full messages + `reward_info` stored |
| TheAgentCompany | **not done** | the English-keyword checkpoint (admin-ask-for-meeting-feedback CP5) is evaluated inside the task container against live RocketChat/ownCloud state; stored files do not contain it. If the keyword check accepted the Bangla equivalent, that task would go 4/6 → 6/6 (EN-pass/BN-fail → both pass), but this is **not verified** |
| WorkBench | **not done** | the pilot gemma/gpt-oss traces live in a different repo copy not present in this workspace (`workbench/` here only holds the upstream results) |
| OfficeBench | **not done** | raw outputs / `failure_codes_all_runs.json` not present in this workspace |

## Fix 1: Bengali digits in the `communicate_info` check (exact, deterministic)
The τ² grader checks `communicate_info` strings by ASCII substring in assistant messages. Normalising Bengali digits (০–৯) to ASCII before the check changes **2 sims**, both gemma Bangla airline (task 3: `4` vs `৪টি`; task 11: `5244`). No EN run and no gpt-oss run changes.
Effect on the paired result (gemma primary, n = 218): BN 38.1% → 39.0%, EN-pass/BN-fail 40 → 39, EN-fail/BN-pass 15 → 16, McNemar p 0.001 → 0.003. Airline alone: p 0.013 → 0.057 (it loses nominal significance). **Conclusion: this artifact is real but tiny; it does not explain the gap.**
Remaining unmet `communicate_info` (e.g. totals 1628, 1786, 23553) are unmet in English too, so they are agent misses, not grader artifacts. The mock task's NL-style `communicate_info` fails in every condition (mock is excluded from all analysis).

## Fix 2: symmetric premature-STOP/TRANSFER removal (heuristic, not exact)
Detector: run ends by `user_stop`, reward < 1, a required action was never called by anyone, the last agent turn was text-only containing a question, and the final user message is short (it confirms and ends/transfers). A pair is dropped if flagged in **either** language ("symmetric") — the one-sided version is shown only to demonstrate the bias.

Flag rates: gemma BN 50/247 (20%), gemma EN 30/246 (12%), gpt-oss BN 5/220, gpt-oss EN 3/160.

| model | filter | n pairs | EN | BN | gap | PF / FP | McNemar p |
|---|---|---|---|---|---|---|---|
| gemma | none | 218 | 49.5% | 38.1% | 11.5 pp | 40 / 15 | 0.001 |
| gemma | **symmetric** | 156 | 58.3% | 51.3% | **7.1 pp** | 23 / 12 | **0.090** |
| gemma | one-sided (BN only) | 172 | 52.9% | 48.3% | 4.7 pp | 23 / 15 | 0.256 |
| gpt-oss | none | 149 | 38.9% | 39.6% | −0.7 pp | 26 / 27 | 1.000 |
| gpt-oss | symmetric | 143 | 40.6% | 41.3% | −0.7 pp | 26 / 27 | 1.000 |

Reading: removing premature-termination runs in both languages shrinks gemma's gap from 11.5 to about 7 pp and the difference is no longer significant (p = 0.09), consistent with the earlier symmetric result (≈10 pp, p = 0.061, 130-task set). About a third of the pairs are dropped, though, so the 7 pp is a fragile estimate. gpt-oss is unaffected (almost no flags).

**Detector precision is modest.** A hand check of 6 random gemma flags found about 3 true premature stops/transfers (e.g. retail task 41: user confirms and `###STOP###` before the exchange tool call; transfer accepted with `###TRANSFER###` before `transfer_to_human_agents` was called) and about 3 false positives (end-of-task "anything else?" questions where the action was actually wrong, not unexecuted). The numbers above are therefore an upper bound on artifact removal. A human-verified filter is needed before claiming a number in the paper.

## Take-away for the "a pass does not mean capability" angle
- Grader-text artifact (digits): exists, flips 2 of 492 gemma BN sims, negligible in aggregate.
- Simulator-termination artifact: potentially large (up to ~20% of gemma BN and ~12% of gemma EN runs flagged) and it changes the significance of the gemma gap, but the detector is a heuristic.
- The other grader artifacts found earlier (TheAgentCompany English keyword, WorkBench strict table/ID comparison, OfficeBench translated literals) are real but could not be re-graded here.
