# Pilot report — WorkBench EN vs BN, gemma4:e4b, condition C1 vs C0

Date: 2026-10-10 · Interactive version: `results/comparisons/pilot_ollama-gemma4-e4b_c1_vs_c0/report.html`.

## Setup
- **Data, model, settings, code:** as in `pilot_ollama-gemma4-e4b_c6_vs_c0/report.md` (gemma4:e4b on a Colab GPU via a Cloudflare tunnel, temperature 0; commit 1e5a846 plus uncommitted provider and Windows fixes).
- **Reference C0:** the same all-English run as in the C6 comparison (interrupted after 61 tasks by a tunnel outage, resumed on a new session).
- **Condition C1:** Bangla task text; English system prompt and tool descriptions; free reply language. Ran 2026-10-10 17:07–18:04 on the second tunnel, without interruption.
- **Requests:** 296 C0 + 293 C1 = 589, counted from the saved traces. 4 connection errors were retried successfully (3 requests); no task was lost.

## Results
| metric | C0 (EN) | C1 (BN task) | Δ (C1−C0) | 95% CI |
|---|---|---|---|---|
| completion | 65.6% | 62.2% | −3.3 pp | [−13.3, +6.7] |
| harmful side effects | 14.4% | 18.9% | +4.4 pp | [−2.2, +11.1] |

Paired outcomes: 46 both correct, 21 both wrong, 13 only C0, 10 only C1. Exact McNemar p = 0.68.

| domain (n=15) | C0 | C1 | side effects C0 | side effects C1 |
|---|---|---|---|---|
| email | 73% | 80% | 0% | 0% |
| calendar | 60% | 53% | 13% | 0% |
| analytics | 67% | 67% | 0% | 0% |
| project_management | 73% | 67% | 20% | 27% |
| customer_relationship_manager | 73% | 80% | 13% | 20% |
| multi_domain | 47% | 27% | 40% | 67% |

For comparison, gemma4:31b C1 vs C0: 82.2% vs 81.1%.

## Failure analysis (details: `failure_analysis.md`, labels: `failure_labels.csv`)
- 31 C0 and 34 C1 failed runs were labelled. Primary labels C0 vs C1: reasoning 10 vs 17, tool_use 11 vs 9, control_flow 6 vs 3, planning 4 vs 2, multilingual – vs 3.
- 11 of the 13 C1-only failures are also C6 failures on the same task; the Bangla task text, which C1 and C6 share, drives them.
- **Owner dropped after "Name-এর"** in pm:49, crm:46 and crm:66 (C0: 0 of 3); crm:66 deleted 4 customers of other reps.
- **"আগামী শুক্রবার" → 12-01** in md:120, md:169 and md:200, but 12-08 in md:130.
- Other Bangla-linked cases (secondary): "2023-11-10 থেকে" read as one day (analytics:42); "কোনো সময়" (at any time) read as the period total (md:182); "গত সপ্তাহে" as the past 7 days (email:41).
- **Language behaviour:** with a free reply language, 79/90 answers are in Bangla, 10 in English and 1 in Vietnamese (calendar:88). 0 of 242 tool calls carry Bangla script; no invalid tool names.

## Findings
- No detectable completion gap: 65.6% English vs 62.2% with the Bangla task text, McNemar p = 0.68.
- C1 and C6 fail on largely the same tasks for the same reasons, so the English system prompt does not protect against the Bangla-only errors.
- The dropped owner in "Name-এর" is repeatable across both Bangla conditions (3/3 tasks each) and absent in English.
- Without a reply-language instruction, the model occasionally answers in English or another language (11/90).

## Threats to validity
- As for the C6 comparison: two Colab sessions for the English run (model build not verified after the restart), uncommitted harness changes, unreviewed translations, one run per side with no repeat, n = 90 (15 per domain), a single model annotator.

## Recommendations
See `pilot_ollama-gemma4-e4b_c6_vs_c0/report.md`. In addition: a C2 run (Bangla task and system prompt, free reply) would show whether the forced-Bangla instruction or the Bangla system prompt explains the remaining C6–C1 differences.
