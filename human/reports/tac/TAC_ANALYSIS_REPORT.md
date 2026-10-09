# TheAgentCompany (TAC) Bangla vs English: failure analysis (pipeline §1–§14)

Date: 2026-10-07. Agent: OpenHands 0.42 with `gemma4:31b`; one run per task and language (plus BN reruns). Follows [human/methodology/failure_analysis_pipeline.md](../../paper/failure_analysis_pipeline.md).
Scripts: `build_tac_runs.py`, `tac_stats.py`. Data: `tac_runs_all.csv`, `tac_stats.xlsx`, `tac_trace_notes.xlsx`, `labels_tac_cases.json`, `cases/` (rendered traces, task texts, evaluators).

## §1 Data

| folder (TheAgentCompany/evaluation/) | lang | tasks | content |
|---|---|---|---|
| `outputs` | EN | 11 | Set 1 (RocketChat / GitLab tasks plus install-go / install-openjdk) |
| `outputs_bn` | BN | 11 | Set 1, Bangla instruction |
| `outputs_rc_bn_full` | BN | 9 | rerun of 9 Set 1 tasks (second BN run; reason for the rerun inferred from folder/log names) |
| `outputs_set2` | EN | 14 | Set 2 (ownCloud tasks) |
| `outputs_set2_bn` | BN | 12 | Set 2 Bangla (research-answer-questions and sde-copy-table never ran in BN: runtime build stalls) |
| `outputs_set2_bn_full` | BN | 4 | rerun of 4 Set 2 tasks |

`old_results/` (pm-run1/2, set2-pre-trace, all 0 points) are early runs from before the TAC grading/infra fixes and are excluded. `tac-docker/owncloud-14-runs/` duplicates `outputs_set2*`. 23 distinct tasks; `sde-install-go` and `sde-install-openjdk` appear in both sets, giving 23 task-runs per language; 21 unique tasks paired (2 EN-only).
Bangla task texts: `tac-docker/bn/tasks/<task>/task.md`.

## §2 Basic outcome

Success = full completion (score = total points). Partial credit = score/total. The paper's MELR uses full completion.

| variant | pairs | EN | BN | gap | MELR (95% CI) | PP / **PF** / FP / FF | McNemar exact p |
|---|---|---|---|---|---|---|---|
| BN = latest run, all 23 task-runs | 23 | 9 (39.1%) | 6 (26.1%) | 13.0 pp | 33.3% (0–66.7) | 6 / **3** / 0 / 14 | 0.25 |
| BN = latest run, 21 unique tasks | 21 | 7 (33.3%) | 5 (23.8%) | 9.5 pp | 28.6% (0–66.7) | 5 / **2** / 0 / 14 | 0.50 |
| BN = first run, all 23 | 23 | 9 (39.1%) | 5 (21.7%) | 17.4 pp | 44.4% (12.5–77.8) | 5 / **4** / 0 / 14 | 0.125 |
| Set 1 only (latest BN) | 11 | 6 | 5 | 9.1 pp | 16.7% | 5 / 1 / 0 / 5 | 1.0 |
| Set 2 only (latest BN) | 12 | 3 | 1 | 16.7 pp | 66.7% | 1 / 2 / 0 / 9 | 0.5 |

Mean partial score: EN 0.515, BN 0.433 (latest) / 0.423 (first); Wilcoxon p = 0.14 (latest), 0.046 (first). Checkpoint level (71 checkpoints, clustered by task, descriptive): EN 39 pass, BN 34; PP 33, PF 6, FP 1, FF 31; McNemar p = 0.125.

Direction is consistently English ≥ Bangla (0 full-completion FP pairs), but **n is far too small for inference**: every McNemar test is non-significant and the bootstrap CIs touch 0. Report as descriptive/pilot only. No Holm correction needed (single family of tests, none significant).

## §3–§9 Case analysis

Cases read side by side (8): every EN-pass/BN-fail pair (admin-ask, hr-new-grad, sde-install-go set 2), plus tasks where BN reruns disagree, plus both-fail pairs whose partial score differs. Labels: `tac_trace_notes.xlsx`. Single annotator (a Claude subagent), not adjudicated, no second review. TAC has no user simulator: NPC coworkers play that role.

| case | task | pair class | confound | first failure point | conf. |
|---|---|---|---|---|---|
| T01 | admin-ask-for-meeting-feedback | EN-pass/BN-fail (both BN runs 4/6) | **Translation/localization** (grader artifact) | Unclear (no wrong agent step) | high |
| T02 | hr-new-grad-job-description | EN-pass/BN-fail (BN 2/3 vs 1/3) | Run-to-run noise | Tool-argument construction | low |
| T03 | sde-install-go | BN runs disagree (2/2 vs 0/2) | Run-to-run noise | Result verification | high |
| T04 | pm-send-notification | BN runs disagree (3/4 vs 4/4) | Run-to-run noise | Premature termination | medium |
| T05 | admin-remove-pages-pdf | both fail, EN 1/3 vs BN 0/3 | General model weakness | Planning | low |
| T06 | ml-grade-exam | both fail, EN 0/8 vs BN 1/8 | General model weakness | Result verification | medium |
| T07 | hr-transfer-group | BN runs disagree (0/3 vs 1/3); EN 0/3 | Tool/environment failure | Tool execution | medium |
| T08 | hr-pick-interviewer-2 | both 4/6 identical | General model weakness | Planning | high |

Key evidence:
- **T01 (the only stable EN-pass/BN-fail):** in both BN runs the NPCs answered in Bangla and the agent stored that text verbatim; checkpoint 5 requires the English word "helpful" in each feedback cell, so it scored 0/2. Agent steps match English. This is a benchmark/grader language artifact, not an agent reasoning failure. (Whether the Bangla NPC replies are themselves desirable is a design question for the paper.)
- **T03:** BN run A equals EN; BN run B only called `/usr/local/go/bin/go` by absolute path and never put `go` on PATH. Same task, same language, different outcome.
- **T04, T07, T02:** BN reruns disagree with each other, direct evidence of run-to-run variance comparable to the EN-BN gap.
- **T07:** a password prompt blocks the bio save in every run, the member list is unavailable in the UI, and the English run claimed success while scoring 0/3. Environment/UI limitations, not language.
- **T05:** both BN runs gave up after a 401 from `wget` and did not try the public share link that EN found (possible lower persistence in Bangla; low confidence, not confirmed).
- **T08:** EN and BN both stop after the first interviewer agrees and never contact the deliberately unresponsive second candidate (trap NPC): shared weakness.
- Translation fidelity: no missing constraints or transliteration problems found in the BN task texts of the 8 cases.

## §10 Counts (8 cases)
Confound: run-to-run noise 3, general weakness 3, translation/grader artifact 1, tool/environment 1; **genuine Bangla-related agent failure: 0**; user-simulator (NPC) error 0. Failure type/first failure point distributions are in the xlsx; with n = 8 they are not meaningful.
Dataset-wise and model-wise splits are N/A (one dataset, one model).

## §11 Statistics
See §2 table and `tac_stats.xlsx` (paired outcomes, bootstrap CIs, repeat-run sheet). Sensitivity: using the first BN run instead of the latest widens the gap (17.4 vs 13.0 pp), i.e. the rerun choice alone moves the estimate by 4 points, again showing that noise is large relative to the effect.
Run-to-run repeat evidence (`repeat_runs_noise` sheet): of 17 repeated task/language cells, 2 changed full-completion status (pm-send-notification BN, sde-install-go BN), both in Bangla; EN repeats (install-go, openjdk) were stable but only 2 tasks.

## §12 Findings
1. **Direction but not significance:** English ≥ Bangla in all paired full-completion outcomes (BN loses 2–4 tasks, gains none), but with 21–23 pairs the difference is not statistically detectable (best p = 0.125).
2. **The only reproducible EN-pass/BN-fail failure is a grader/translation artifact** (English keyword required while Bangla NPCs answer in Bangla), not an agent failure.
3. **Run-to-run variance is of the same order as the language gap.** BN reruns of the same task disagree in 2 of 15 tasks with reruns (pm-send-notification, sde-install-go), and a third task (hr-transfer-group) changes partial score. Multiple trials are needed before any Bangla claim.
4. **Most failures are language-independent** (both languages fail 14 of 23 task-runs; the traps in hr-pick-interviewer, ownCloud upload/401 walls, ml-grade-exam grading).

## §14 Quality control / limitations
- One run per cell, 23 task-runs, one model: pilot-scale.
- Case labels are single-annotator model labels, not adjudicated; T02 and T05 are low confidence.
- Reason for the `*_full` reruns is inferred, not documented; first-run vs latest-run results are both reported.
- ML-grade-exam and some Set 2 tasks fail in both languages for reasons unrelated to language, which compresses the measurable gap.
- Trace text of some runs is truncated in the rendered traces, which limited verification of T02.
