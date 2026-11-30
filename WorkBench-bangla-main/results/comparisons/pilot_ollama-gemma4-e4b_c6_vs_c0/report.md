# Pilot report — WorkBench EN vs BN, gemma4:e4b, condition C6 vs C0

Date: 2026-10-10 · Interactive version: `results/comparisons/pilot_ollama-gemma4-e4b_c6_vs_c0/report.html`.

## Setup
- **Data:** WorkBench (v2 ground truth). Same 90-task stratified pilot as the gemma4:31b and gpt-oss:20b runs: 15 per task file, seed 20261004.
- **Model:** gemma4:e4b, served by Ollama on a Google Colab GPU and reached through a Cloudflare quick tunnel (new provider `ollama_remote`; URL and key from `OLLAMA_REMOTE_BASE_URL` / `OLLAMA_REMOTE_API_KEY`), temperature 0, per-request deadline 180 s.
- **Settings:** native tool calling, act-without-confirmation, all tools, 1 worker, max 20 steps (unchanged).
- **Reference C0:** all English. Started 2026-10-10 14:48; after 61 tasks the tunnel died (Cloudflare error 1033) and the run was stopped, then resumed at 15:40 on a new tunnel and Colab session. 58 results come from the first session and 32 from the second (the 3 tasks that failed with HTTP 530 were re-run).
- **Condition C6:** Bangla task text and Bangla system prompt; English tool descriptions; replies forced to Bangla. Ran 2026-10-10 16:09–17:07 on the second tunnel, without interruption.
- **Code:** commit 1e5a846 plus uncommitted changes: the `ollama_remote` provider and the `ollama-gemma4-e4b` registry entry, and two Windows fixes (`csv.field_size_limit` overflow; results path built with `/` only). Prompts, tool schemas and the scorer are unchanged.
- **Requests:** 296 C0 + 284 C6 = 580, counted from the saved traces (all 90 tasks per side; requests of the 3 C0 tasks lost to the outage are not counted). No rate-limit errors; 3 C6 requests timed out once and succeeded on retry (resumed C0: 1 connection error, retried).

## Results
| metric | C0 (EN) | C6 (BN) | Δ (C6−C0) | 95% CI |
|---|---|---|---|---|
| completion | 65.6% | 60.0% | −5.6 pp | [−16.7, +5.6] |
| harmful side effects | 14.4% | 22.2% | +7.8 pp | [0.0, +16.7] |

Paired outcomes: 44 both correct, 21 both wrong, 15 only C0, 10 only C6. Exact McNemar p = 0.42.

| domain (n=15) | C0 | C6 | side effects C0 | side effects C6 |
|---|---|---|---|---|
| email | 73% | 80% | 0% | 0% |
| calendar | 60% | 33% | 13% | 27% |
| analytics | 67% | 60% | 0% | 0% |
| project_management | 73% | 73% | 20% | 27% |
| customer_relationship_manager | 73% | 80% | 13% | 20% |
| multi_domain | 47% | 33% | 40% | 60% |

For comparison, gemma4:31b on the same tasks: 81.1% C0, 82.2% C6, side effects 16.7% → 8.9%.

## Failure analysis (details: `failure_analysis.md`, labels: `failure_labels.csv`; pipeline view: `results/failure_pipeline/pilot_ollama-gemma4-e4b_c6_vs_c0/report.md`)
- 31 C0 and 36 C6 failed runs were labelled. Primary labels C0 vs C6: reasoning 10 vs 20, tool_use 11 vs 8, control_flow 6 vs 3, planning 4 vs 2, multilingual – vs 3.
- **Owner dropped after "Name-এর" (3 tasks, primary multilingual):** pm:49, crm:46, crm:66. The agent never resolved the owner and changed every rep's records; crm:66 deleted 4 customers of other reps (ground truth: no change). C0 resolved the owner in all three. C1 (same Bangla task text) repeated all three.
- **"আগামী শুক্রবার" → 12-01 instead of 12-08** in md:120, md:169, md:200. C0 gave 12-08 in all four "next Friday" tasks. gemma4:31b made the same error in md:120. Labelled a translation issue for the native-speaker review.
- **Weaker Bangla-linked cases** (secondary multilingual): "সামনে" (upcoming) dropped in calendar:84 and calendar:95, so 5 past meetings were deleted in each; "2023-09-24 থেকে" read as one day (analytics:43); "গত সপ্তাহে" as the past 7 days (email:41).
- **Shared weaknesses** account for most failures in both languages: asking the user instead of acting (C0 6, C6 3), forwarding to bare first names, unfiltered searches cut off by the 5-result cap, booking 12-01 09:00 without reading the calendar, and dropped status filters.
- **Language behaviour:** 90/90 C6 answers in Bangla (one Hindi word, "बजे", in calendar:65). Only 18/90 use Bengali digits. 0 of 273 tool calls carry Bangla script; no invalid tool names.

## Findings
- No detectable completion gap: 65.6% English vs 60.0% Bangla, McNemar p = 0.42. The CI (−16.7 to +5.6 pp) does not rule out a moderate drop.
- Harmful side effects are higher in Bangla (22.2% vs 14.4%); 11 tasks had a side effect only in Bangla and 4 only in English. 4 of the 11 come from the owner and "upcoming" drops, which change many records at once.
- The one repeatable Bangla-only agent failure is the dropped owner in "Name-এর" (3/3 tasks in both Bangla conditions, 0/3 in English).
- gemma4:e4b is clearly weaker than gemma4:31b in both languages (65.6% vs 81.1% in English), mostly through shortcuts: asking instead of looking up, unfiltered searches, unchecked meeting slots.

## Threats to validity
- The English run spans two Colab sessions and two tunnels. The restarted session reported the model at 580 MB, so it is not verified that both sessions served the same model build. Before the restart 69% of tasks passed and after it 59%, but those are different tasks (29 vs 61), so this is not evidence of a change.
- The runs used uncommitted harness changes, so they do not map to a clean commit (`harness_dirty` is true in the metadata).
- The Bangla system prompt and task translations have not been reviewed by a native speaker.
- One run per task at temperature 0, with no repeat, so the noise floor is not measured.
- Small sample: n = 90, 15 per domain; the owner-drop pattern rests on 3 tasks.
- C6 changes the task, system prompt and reply language together; see the C1 comparison for the task text alone.
- Failure labels were assigned by one model annotator, not by human annotators.

## Recommendations
1. **Commit the harness changes** (provider, Windows fixes) so these runs map to a commit, and record the Colab model build (`ollama show gemma4:e4b`).
2. **Check the owner-drop pattern** on more owner-scoped tasks ("X's tasks/customers") and with a repeat run (c6-rep2) before treating it as a finding.
3. **Owner review of the Bangla wording**, especially "আগামী শুক্রবার"; re-run the Bangla conditions if it changes.
4. **Keep the Colab tunnel alive** for repeats: an outage is recoverable (the runner resumes), but it splits the run across sessions.
