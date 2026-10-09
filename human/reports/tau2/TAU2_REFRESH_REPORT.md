# τ²-bench Bangla vs English: refreshed failure analysis (pipeline §1–§14)

Date: 2026-10-07. Model(s): `gemma4:31b` and `gpt-oss:20b` (Ollama), 1 trial per task and language.
Follows [human/methodology/failure_analysis_pipeline.md](../../paper/failure_analysis_pipeline.md). It **refreshes** the earlier 130-task analysis ([human/reports/tau2/earlier_130task_results.md](../../paper/results_steps_1_2_3.md)) with all runs completed since then.

## What changed since the 130-task analysis

| item | earlier | now |
|---|---|---|
| gpt-oss telecom gradeable pairs | 29 | fix reruns (`oss_en_fix*`, `oss_bn_fix_*`, `gemma_bn_fix_*`) raised it to 46 (19 gpt-oss telecom tasks still unpaired) |
| tasks gradeable in all 4 conditions (gemma EN/BN + gpt-oss EN/BN) | 130 | **149** |
| gemma, all gradeable (primary + teammate 250) | 435 | **437** (218 primary + 219 teammate) |
| gpt-oss, all gradeable | 130 | **149** |
| EN-pass/BN-fail cases with trace notes | 47 | **66** (46 kept + 20 new) |
| `gap3_*` runs (gpt-oss EN retail/banking) | n/a | unusable: all 40 EN sims ended in infra error (quota), so no new pairs |

Rule for rebuilding: for every (model, language, domain, task) take a non-error result if any run has one, otherwise the latest run. Smoke runs, `s3_*` (second EN trial with no BN pair) and early timestamp runs are excluded. Script: `build_current.py`; table: `paired_current.csv`.

## §2 Basic outcome (pass = reward ≥ 1; infra-error runs dropped on both sides; mock excluded)

| set | n | EN | BN | gap EN−BN (95% CI) | MELR (95% CI) | PP / **PF** / FP / FF | McNemar exact p |
|---|---|---|---|---|---|---|---|
| gemma, all-4 intersection | 149 | 56.4% | 43.0% | 13.4 pp (n/a, see xlsx) | 23.8% (9.5–37.5) | 51 / **33** / 13 / 52 | 0.005 |
| gpt-oss, all-4 intersection | 149 | 38.9% | 39.6% | −0.7 pp | −1.7% (−30.6–20.8) | 32 / **26** / 27 / 64 | 1.000 |
| gemma, all gradeable (primary+teammate) | 437 | 41.6% | 31.6% | 10.1 pp | 24.2% (12.6–34.1) | 96 / **86** / 42 / 213 | <0.001 |
| gemma, primary only | 218 | 49.5% | 38.1% | 11.5 pp | 23.1% (10.2–34.8) | 68 / **40** / 15 / 95 | 0.001 |
| gemma, teammate 250 only | 219 | 33.8% | 25.1% | 8.7 pp | 25.7% | – / **46** / 27 / – | 0.034 |
| gpt-oss, all gradeable | 149 | 38.9% | 39.6% | −0.7 pp | −1.7% | 32 / **26** / 27 / 64 | 1.000 |

Full CIs, Wilson intervals, per-domain rows, odds ratios, Cohen's g: `tau2_refresh_stats.xlsx`.

Per domain (gemma all gradeable; Holm over 4 domains): airline 66.0→46.0% (p=0.013, Holm 0.052); retail 67.6→52.7% (0.061, 0.123); telecom 43.3→33.6% (0.028, 0.083); banking 5.2→3.1% (0.5). **No domain survives Holm individually; the pooled gemma effect does.**
gpt-oss per domain: airline −6.3 pp, retail +17.1 pp (p=0.092), telecom −10.9 pp (BN better), banking 0. None significant.

Model difference (paired bootstrap, all-4, n=149): gemma gap − gpt-oss gap = 14.1 pp (95% CI 1.3–26.8, p=0.032); without telecom 14.6 pp (1.9–27.2, p=0.024).

Sensitivity: gemma without telecom 40.0→29.5% (MELR 26.1%, p=0.001); gemma primary without telecom 51.1→35.9% (p<0.001); gpt-oss without telecom gap +3.9 pp (p=0.54).

**Change vs the 130-task report:** gemma MELR 25.0%→23.8%, p 0.006→0.005; gpt-oss MELR −4.2%→−1.7%. Conclusions unchanged: the raw Bangla drop is model-dependent.

## §3–§9 Labelling the new cases

Pipeline §3 order: all EN-pass/BN-fail (PF) cases first. Of the 66 current primary-run PF cases (gemma 40, gpt-oss 26), 46 already had trace notes (still PF). **20 new PF cases** (gemma 11, gpt-oss 9; telecom 18, banking 2) were read side by side (EN vs BN trace + ground truth) and labelled with the §5–§8 taxonomy. Files: `new_case_traces/` (rendered traces + ground truth), `labels_new_A.json`, `labels_new_B.json`, merged table `tau2_refresh_trace_notes_all.xlsx`.

Caveats on the new 20 labels: single annotator (a Claude subagent), **no second review or adjudication yet**; 13 medium and 7 low confidence, none high. The earlier 46 are the adjudicated labels (15 high, 31 medium). The 46 teammate-250 PF cases (gemma) have **no local traces** (only the xlsx), so they are counted quantitatively only.

## §10 Counts, EN-pass/BN-fail with notes (n = 66; BN-side labels)

### 10.3 Confound

| confound | gemma (40) | gpt-oss (26) | total (66) |
|---|---|---|---|
| Bangla user-simulator error | 19 | 16 | **35 (53%)** |
| General model weakness | 14 | 7 | 21 (32%) |
| Genuine Bangla-related agent failure | 6 | 2 | **8 (12%)** |
| Translation/localization | 1 | 0 | 1 (2%) |
| Unclear | 0 | 1 | 1 (2%) |
| Tool/environment, Benchmark ambiguity | 0 | 0 | 0 |

By domain (all 66): retail 21 (simulator 19, general 1, genuine 1); telecom 28 (simulator 14, general 11, genuine 3); airline 15 (general 9, genuine 3, simulator 2, translation 1); banking 2 (genuine 1, unclear 1).

### 10.1 / 10.2 Failure type and first failure point (all 66)

| failure type | n | first failure point | n |
|---|---|---|---|
| Dialogue-state failure | 23 | Premature termination | 12 |
| Wrong tool/action | 9 | Entity or slot grounding | 12 |
| Understanding failure | 9 | Planning | 11 |
| Planning failure | 7 | Tool selection | 7 |
| Wrong tool argument | 6 | Task constraint preservation | 7 |
| Verification failure | 5 | Tool-argument construction | 6 |
| Premature abandonment | 5 | Result verification | 4 |
| Unclear | 2 | Instruction understanding 3, Unclear 3, Final response only 1 | |

Per model tables: `tau2_refresh_counts.xlsx` (sheets `gemma_*`, `oss_*`, `ALL_*`).

### New-20 patterns (what the refresh added)
- Telecom: the Bangla **user simulator** often replies in English or *narrates* a device action ("I reseated the SIM") without making the device tool call, so the required user-side actions never run (N11, N13, N16, N17, N20); `###TRANSFER###` appended to the confirming message before the agent can call `transfer_to_human_agents` (N14, N19); role reversal (user asks the agent for the SIM PIN, N18); internal line ID given as an answer (N17).
- Agent-side: in 4 gemma cases the Bangla agent calls device-side tools itself or gives vague free text instead of naming the tool for the user to run (N05, N06 labelled Genuine, N04 partly). Wrong-line choice (L1001 vs L1002) appears in both languages (N04, N13, N17).
- Two weak labels: N15 looks like run-to-run noise; N01 (banking) is Unclear because the user-side `apply_for_credit_card` argument is not visible in either trace.

### §10.4 Filtering (one-sided, reference only)
| model | filter | n | EN | BN | gap | PF/FP | p |
|---|---|---|---|---|---|---|---|
| gemma | none | 218 | 49.5% | 38.1% | 11.5 pp | 40/15 | 0.001 |
| gemma | minus simulator-labelled | 199 | 44.7% | 41.7% | 3.0 pp | 21/15 | 0.405 |
| gemma | minus simulator + translation | 198 | 44.4% | 41.9% | 2.5 pp | 20/15 | 0.500 |
| gpt-oss | none | 149 | 38.9% | 39.6% | −0.7 pp | 26/27 | 1.000 |
| gpt-oss | minus simulator-labelled | 133 | 31.6% | 44.4% | −12.8 pp | 10/27 | 0.008 |

Same warning as before: this filter removes artifacts only from the EN-pass/BN-fail side and **biases toward BN ≥ EN** (it turns gpt-oss into "Bangla significantly better"). FP cases were not symmetrically adjudicated. Do not use as a headline; the symmetric premature-STOP filter from the earlier report (gemma gap ≈ 10 pts remaining, p=0.061) was **not recomputed** here.

## §12 Findings (updated)

1. **Raw degradation is model-dependent and survives the refresh.** Gemma loses 13.4 pp on 149 all-4 tasks (MELR 23.8%, p=0.005) and 10.1 pp on all 437 gradeable tasks (MELR 24.2%, p<0.001); gpt-oss shows none (−0.7 pp). The gemma-vs-gpt-oss difference is 14.1 pp (CI 1.3–26.8).
2. **A majority of EN-pass/BN-fail cases are not agent-side Bangla failures.** 35 of 66 (53%) are labelled Bangla user-simulator error (retail 19, telecom 14), 21 (32%) General weakness, only 8 (12%) Genuine Bangla-related. After removing simulator/translation cases gemma's gap shrinks to ~2.5–3 pp, but the filter is one-sided (see above).
3. **Where genuine failures cluster:** entity grounding (12 first-failure-point labels), planning (11), premature termination (12, mostly simulator-driven). Not tool syntax.
4. **Telecom is where the simulator matters most:** the user must act on a simulated device, and the Bangla user simulator narrates instead of calling tools; telecom BN is *better* than EN for gpt-oss (+10.9 pp) and nearly flat for gemma.
5. Per-domain effects do not survive Holm correction; the pooled gemma effect does.

## §14 Quality control

| item | status |
|---|---|
| task IDs aligned EN/BN | yes: built by (model, domain, task_id) from results.json |
| denominators on every metric | yes |
| PF separated from FF | yes |
| translation / simulator / tool confounds counted separately | yes (10.3) |
| second reviewer | earlier 47: yes (κ=0.39 on fine confound, 0.71 on artifact-vs-agent). **New 20: no** |
| adjudication | earlier 47 yes; new 20 no |
| strong claims only after filtering | claims above are limited accordingly |

## Limitations
- One trial per task; run-to-run noise not measured (N15, N12 and the TAC-style variance suggest it matters). Tasks are clustered (same user across tasks), so McNemar p-values are optimistic.
- New-20 labels are single-annotator model labels (7 low confidence); all labels are model-made, native-speaker review of translations still pending.
- Teammate 250 (gemma only) has no traces locally: no trace-level labels for 46 PF cases.
- 19 gpt-oss telecom tasks remain unpaired; retail/banking gpt-oss largely excluded by quota or the gpt-4.1 nl-judge (24 retail, 26 banking).
- gap3 gpt-oss reruns failed on quota and added nothing.
- Fix-run provenance (why each `*_fix_*` run exists) was inferred from folder names and `run_fix.sh`, not from a changelog.

## Files (all in `analysis/tau2_refresh/`)
`build_current.py`, `stats_current.py`, `make_new_cases.py`, `export_new_traces.py`, `merge_labels_counts.py`; `paired_current.csv`, `full_current.pkl`, `tau2_refresh_stats.xlsx`, `tau2_refresh_counts.xlsx`, `tau2_refresh_trace_notes_all.xlsx`, `tau2_refresh_onesided_filter.csv`, `new_case_traces/`, `labels_new_A.json`, `labels_new_B.json`.
