# Project status: Bangla vs English agent evaluation (COLING 2027 paper)

_Written 2026-10-07. Working folder: `research/agent-company-bn/`._

## 1. Goal
Measure how Bangla localization changes the reliability of tool-using LLM agents, and diagnose *where* trajectories break (not only "Bangla is lower"). Main metric **MELR** = (EN − BN)/EN. Method: paired EN/BN runs, McNemar + Holm, bootstrap CIs, and the failure-analysis pipeline in [human/methodology/failure_analysis_pipeline.md](human/methodology/failure_analysis_pipeline.md) (trace notes → first failure point → failure type → confound → counts → findings).
Models: `gemma4:31b` (all benchmarks), `gpt-oss:20b` (τ², WorkBench). All via Ollama; 1 trial per cell.
Paper material: `paper/` (COLING_2027.pdf, structure v1/v2, methodology, paper_ready_insert_guide, earlier_130task_results.md, appendix, references, figures).

## 2. Benchmarks and where each stands

| benchmark | what | data / status | analysis file |
|---|---|---|---|
| **τ²-bench** (airline, retail, telecom, banking, mock) | LLM user simulator + tools, DB-state grading | gemma: Set 1 (250) EN+BN done; Set 3 (2nd EN trial) EN done, BN **not run** (quota 429); teammate 250 new tasks (gemma EN+BN) done, only as xlsx (no local traces). gpt-oss: EN+BN done for most; many retail/banking excluded (quota, gpt-4.1 nl-judge); fix reruns added | earlier: [human/reports/tau2/earlier_130task_results.md](human/reports/tau2/earlier_130task_results.md); **refreshed today: [human/reports/tau2/TAU2_REFRESH_REPORT.md](human/reports/tau2/TAU2_REFRESH_REPORT.md)** |
| **WorkBench** (90 tasks, 6 domains) | single-turn office tools, no user simulator | gemma and gpt-oss C0 (EN) vs C6 (BN) done | [human/reports/workbench/gemma_report.md](human/reports/workbench/gemma_report.md) (gemma), [human/reports/workbench/gpt-oss_report.md](human/reports/workbench/gpt-oss_report.md) (gpt-oss) |
| **TheAgentCompany** (OpenHands, 23 tasks) | long-horizon company tasks, NPC coworkers, checkpoint grading | EN and BN done for 21 paired unique tasks (23 task-runs), BN reruns for 13 tasks; 2 tasks EN-only | **new today: [human/reports/tac/TAC_ANALYSIS_REPORT.md](human/reports/tac/TAC_ANALYSIS_REPORT.md)** |

(The "analyze folder" you referred to is `paper/analysis/`; it holds the WorkBench reports and the τ² results PDF. The OfficeBench PDF there is `failure_analysis_report_office_bench.pdf`.)

## 3. Headline results so far

**τ²-bench (refreshed, 2026-10-07)**
- gemma, 149 tasks gradeable in all four conditions: EN 56.4% → BN 43.0%, MELR 23.8% (CI 9.5–37.5), McNemar p = 0.005. On all 437 gradeable gemma tasks (incl. teammate 250): MELR 24.2%, p < 0.001.
- gpt-oss, 149 tasks: EN 38.9%, BN 39.6%: no degradation (MELR −1.7%).
- Gap difference between models 14.1 pp (CI 1.3–26.8). Per-domain effects do not survive Holm; the pooled gemma effect does. Earlier 130-task numbers (MELR 25.0%, p=0.006) are consistent.
- 66 EN-pass/BN-fail cases with trace notes: **53% Bangla user-simulator error**, 32% general model weakness, **12% genuine Bangla-related**, 2% translation. One-sided filtering shrinks gemma's gap to ~3 pp but biases toward BN ≥ EN (symmetric filter earlier: ~10 pp remains, p = 0.061).
- Shared failure types (earlier analysis): authentication entity grounding (ID or Bengali name sent as name), wrong write arguments, fewer lookups; premature `###STOP###`.

**WorkBench (90 pairs)**
- gemma: EN 81.1%, BN 82.2%: no gap (MELR −1.4%, p = 1.0). 7 EN-pass/BN-fail: 3 general, 2 genuine (relative time phrases, a chart request), 1 translation, 1 ambiguity.
- gpt-oss: EN 58.9%, BN 53.3% (+5.6 pp gap, p = 0.42, n.s.); 15 EN-pass/BN-fail, 93% general, concentrated in tool-argument construction.
- Labels are all by Claude models (annotator, blind reviewer, adjudicator); native-speaker review of translations still pending.

**TheAgentCompany (pilot, 21–23 pairs)**
- Full completion EN 39.1% vs BN 26.1% (latest BN runs; MELR 33%), 0 tasks where BN wins; McNemar p = 0.25 (0.125 using first BN runs): not significant.
- Only stable EN-pass/BN-fail case is a grader artifact (English keyword required while Bangla NPCs reply in Bangla). BN reruns of the same task disagree in 2 tasks: run-to-run variance is as large as the gap.

**Cross-benchmark picture:** degradation is model- and benchmark-dependent (gemma drops on τ², not on WorkBench; gpt-oss does not drop on τ²). Where the gap exists, a large share comes from simulator/grader artifacts rather than agent reasoning. Genuine Bangla-linked failures are few (time-phrase grounding, entity/name grounding, tool-calling behaviour in telecom) and fragile.

## 4. Open work / blockers
1. **τ² Set 3 BN run** blocked by Ollama monthly quota (use a different-account key; `bash run_set3.sh bn`). Also backfill 9 skipped telecom + 12 quota-failed add_telecom EN tasks. See [human/project/TASK_TRACKER.md](human/project/TASK_TRACKER.md).
2. **Teammate 250**: gemma EN/BN done (xlsx only). Their traces would be needed for trace-level labels of their 46 EN-pass/BN-fail cases.
3. **Label quality:** new τ² 20 labels and the 8 TAC labels are single-annotator model labels, not adjudicated; need a second reviewer plus owner spot-check (start with low-confidence ones). Native-speaker translation review pending (WorkBench "গত সপ্তাহে", "আগামী শুক্রবার"; τ² scenarios).
4. **Known translation/sim fixes**: scenario `known_info` keeps raw user IDs (ID-as-name failures); Bangla user simulator replies in English / narrates device actions in telecom / appends `###STOP###` or `###TRANSFER###` early. A symmetric artifact filter (both directions) still needs to be recomputed on the refreshed τ² data; Figures 4–5 of the paper need regenerating.
5. **More trials:** every benchmark is 1 trial per cell; TAC and τ² evidence shows run-to-run noise. Plan: ≥ 3 trials or at least a second trial on core flipped tasks (13 tasks fail in BN for both models on τ²).
6. **Remaining gpt-oss gaps on τ²:** 19 telecom tasks unpaired; 24 retail and 26 banking excluded (gpt-4.1 nl-judge not on Ollama, quota).
7. **TAC:** research-answer-questions and sde-copy-table never ran in BN (runtime build stalls); reason for the `*_full` reruns should be documented.
8. Paper writing: insert blocks from `paper_ready_insert_guide.md` (τ² only so far); add WorkBench and TAC sections; pooled analysis across benchmarks (overall MELR, Holm over dataset × model) not yet computed.

## 5. Environment notes
- TAC runs through `tac-docker/` (Docker Desktop, harness container, preflight). Docker is shared with the user's `dplan-*` / `seed-*` containers: no global prunes; after restarts start `dplan-db → backend → frontend`. Docker Desktop has crashed mid-run before (see memory notes: toggle containerd store, wrapped pulls, `TASK_TIMEOUT=900`).
- τ² runs use `tau2-bench/` (EN) and `tau2-bench-bn/` (BN), v1.0.1, Bangla "levers" via `bn_levers.py`; grading is exact for DB/action checks, `gpt-4.1` nl-judge tasks are dropped on both sides.

## 6. Where things are
- `analysis/` — τ² step1–5 scripts/xlsx (130-task set), merged paired tables, review package; **`analysis/tau2_refresh/`** (today's τ² refresh), **`analysis/tac_analysis/`** (today's TAC analysis).
- `paper/` — drafts, guides, figures, `analysis/` reports for WorkBench/OfficeBench.
- `bn_work/` — Bangla translations and early root-cause scripts.
- `TheAgentCompany/`, `tac-docker/`, `tau2-bench*/`, `workbench/` — code and raw run outputs.
- Handoff docs: [human/project/TASK_TRACKER.md](human/project/TASK_TRACKER.md), [human/project/TEAMMATE_HANDOFF.md](human/project/TEAMMATE_HANDOFF.md), [human/reports/gemma_failure_findings_easy.md](human/reports/gemma_failure_findings_easy.md).
