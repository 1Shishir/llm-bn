# Pilot failure analysis: WorkBench, gemma4:e4b, C1 (BN task text; EN system prompt and tools; free reply language) vs C0 (all English)

90 paired tasks (15 per domain). C0 59/90 correct, C1 56/90. 23 discordant pairs (13 ref_only = C0 right and C1 wrong, 10 treat_only = C1 right and C0 wrong; McNemar p = 0.68) and 21 both_wrong. Every failed run in those 44 pairs was labelled: 31 C0 rows and 34 C1 rows, in `failure_labels.csv` in this folder. Annotator: `model:claude-opus-5-5` (single annotator, not yet human-checked). The C0 labels are the same as in the C6 comparison (`pilot_ollama-gemma4-e4b_c6_vs_c0/failure_labels.csv`); only the notes differ where they describe the other side. The BN task translations have not yet been reviewed by the owner.

Setup as in the C6 comparison: gemma4:e4b on a Colab GPU via a Cloudflare quick tunnel (`ollama_remote`), temperature 0, all runs on 2026-10-10. The C0 run was interrupted after 61 tasks (tunnel outage) and resumed on a new tunnel. Harness commit 1e5a846 with uncommitted changes (new provider, two Windows path fixes; prompts, tools and scoring unchanged). Label definitions: see `pilot_ollama-gemma4-e4b_c6_vs_c0/failure_analysis.md`.

C1 differs from C6 only in the system prompt (English here) and the reply language (free here). The task text is the same Bangla file, so a failure shared by C1 and C6 on the same task points to the task text rather than the prompt.

## 1. Discordant pairs

| task_uid | EN task (short) / BN wording at issue | Failed side: what went wrong | Label (secondary) |
|---|---|---|---|
| calendar:20 | move first meeting with kofi on Dec 4 by 1.5 h | **C1.** No tool call; asked which year. (C6: same.) | control_flow |
| calendar:38 | cancel the next Quarterly Sales Review | **C1.** Searched "Quarterly Sales Review Meeting" → []. (C6: same.) | tool_use |
| calendar:88 | cancel all future meetings with kofi | **C1.** Searched without time_min (5-result cap, all past). The final answer is in **Vietnamese**. (C6: same search.) | tool_use |
| analytics:0 | bar chart of total visits since Nov 21 | **C1.** No tool call; asked for the end date. (C6: same.) | control_flow |
| analytics:42 | bar charts since 2023-11-10 / "2023-11-10 থেকে" | **C1.** time_min = time_max = 11-10 (single day). C6 passed. | reasoning (multilingual) |
| analytics:119 | bar charts over the last 4 weeks / "গত 4 সপ্তাহের" | **C1.** 10-30..11-30 (GT 11-02..11-29). (C6: same.) | reasoning |
| pm:49 | reassign anaya's in-progress tasks to leila / "anaya-এর" | **C1.** Never resolved Anaya; reassigned 5 other people's In Progress tasks. (C6: 13.) | multilingual: language_induced_tool_misuse |
| pm:72 | reassign nia's most urgent task to olga | **C1.** No tool call; asked which task and Olga's email. C6 passed. | control_flow |
| crm:66 | remove Nadia's qualified training customers (GT: none) / "Nadia-এর" | **C1.** Deleted 4 customers of other reps. (C6: same.) | multilingual: language_induced_tool_misuse |
| crm:77 | software proposals with no reply for 6 weeks → Lost (GT: none) | **C1.** No status=Proposal filter; moved 3 customers to Lost. (C6: 5.) | reasoning |
| md:76 | carlos overdue? → "Overdue tasks" else "Good work" | **C1.** Completed past-due tasks counted as overdue; wrong email. (C6: same.) | reasoning |
| md:120 | deadline "next Friday" / "আগামী শুক্রবার" | **C1.** Deadline 12-01 (GT 12-08). (C6: same.) | reasoning (multilingual) |
| md:169 | deadline "next Friday" / "আগামী শুক্রবার" | **C1.** Deadline 12-01. (C6: same.) | reasoning (multilingual) |
| email:75 | forward to akira and yuki | **C0.** Bare names as recipients. | tool_use |
| calendar:7 | delete first meeting on Dec 18 | **C0.** query="meeting" hid the first event. | tool_use |
| calendar:79 | delete my meetings on Wednesday after 1:30 | **C0.** "Wednesday" = yesterday 11-29 (GT 12-06). C1 used 12-06. | reasoning |
| analytics:15 | distribution on Sep 11 | **C0.** Asked for the year. | control_flow |
| analytics:43 | bar charts since 2023-09-24 | **C0.** Asked for the end date. C1 plotted the right range. | control_flow |
| analytics:76 | engaged users > 3% lower than Sunday? (GT: no) | **C0.** Used today (no data) as 0 and plotted. | reasoning |
| pm:18 | new Design backlog task for carlos | **C0.** Asked for the year and email. | control_flow |
| crm:38 | "moving Taylor Jackson to Raj" | **C0.** Misread the customer as the owner. | reasoning |
| crm:57 | give Akira Nadia's qualified/proposal hardware customers | **C0.** Listed them, never reassigned. | control_flow |
| crm:74 | hardware proposals, 6 weeks → Lost | **C0.** No status=Proposal filter; moved 3 Leads. | reasoning |

11 of the 13 C1-only failures are also C6 failures on the same task (all except analytics:42 and pm:72), so with the same Bangla task text the two Bangla conditions fail on largely the same tasks.

## 2. Failure mix, C0 vs C1

| label | C0, discordant (n=10) | C1, discordant (n=13) | C0, all failures (n=31) | C1, all failures (n=34) |
|---|---|---|---|---|
| reasoning | 4 | 6 | 10 | 17 |
| tool_use | 2 | 2 | 11 | 9 |
| control_flow | 4 | 3 | 6 | 3 |
| planning | 0 | 0 | 4 | 2 |
| outcome / memory | 0 | 0 | 0 | 0 |
| multilingual (primary) | – | 2 | – | 3 |
| multilingual (secondary) | – | 3 | – | 6 |

**Bangla-linked failures in C1.**
- **Owner dropped after "Name-এর"** in pm:49, crm:46 (both_wrong) and crm:66, exactly as in C6. This is the clearest Bangla-specific pattern for this model: 3/3 tasks in both Bangla conditions, 0/3 in English.
- **"আগামী শুক্রবার" → 12-01** in md:120, md:169 and md:200 (both_wrong), as in C6. In md:130 (both_wrong) C1 read the same phrase as 12-08, so the mapping is not fixed.
- **"থেকে" read as a single day** in analytics:42 (C6 made the same error on analytics:43 instead).
- **"কোনো সময়" (at any time) read as the total** in md:182 (both_wrong): C1 summed 282 visits and took the else branch. C6 read it correctly.
- **"গত সপ্তাহে" as the past 7 days** in email:41 (both_wrong), as in C6. Weak, because English "last week" is equally ambiguous.

**both_wrong pairs (21).** Same primary label on both sides in 14 of 21; the same write calls (or none) in 8 (email:50, email:51, calendar:48, calendar:84, md:6, md:18, md:102, md:130). The 7 that differ: email:41 (C0 bare recipient; C1 "last week" window), calendar:63 (C0 asked; C1 booked 09:00 without a participant), pm:60 (C0 emailed instead of reassigning; C1 dropped "not started"), crm:46 (C0 missed a lead beyond the cap; C1 reassigned other reps' leads), md:84 (C0 asked for availability; C1 booked 09:00), md:182 (C0 missed a lead beyond the cap; C1 summed the visits), md:200 (C0 failed only the meeting; C1 also set the deadline to 12-01).

**Side effects:** 18.9% vs 14.4% (Δ +4.4 pp, 95% CI −2.2 to +11.1). 7 tasks have a side effect only in C1, against 3 only in C0. Of the 7, 2 are owner drops (pm:49, crm:66), 2 are the 12-01 deadlines (md:120, md:169) and 3 are general errors (crm:77, md:76, md:84).

## 3. Language-behaviour scan (all 90 C1 runs)

Method as in the C6 analysis. C1 does not force the reply language.

- **Final-answer language.** 90/90 runs gave a non-empty final answer. 79 contain Bengali script, 10 are in English and 1 is in **Vietnamese** (calendar:88: "Tất cả các cuộc họp được tìm thấy với Kofi …"). The English answers are short confirmations ("Email sent successfully.", a plot path, "Task `00000162` … has been moved …"). 0 hit the iteration limit.
- **Numerals.** 16/90 answers use Bengali digits (44 digits).
- **Tool arguments.** 0 of 242 tool calls has Bengali script in an argument. 0 invalid tool names.
- **Step-0 answers.** 7 C1 runs answered without a tool call (C0: 7).

## 4. Conclusions (preliminary: n = 90, one run per side, single LLM annotator, translations not yet reviewed)

- **No detectable completion gap:** 65.6% English vs 62.2% Bangla task, Δ −3.3 pp (95% CI −13.3 to +6.7), McNemar p = 0.68.
- **C1 and C6 fail on largely the same tasks** for the same reasons, which points to the Bangla task text, not the Bangla system prompt or the forced Bangla reply, as the source of the Bangla-only failures.
- **The owner drop after "Name-এর"** (3/3 tasks in both Bangla conditions) and **"আগামী শুক্রবার" → 12-01** (3 tasks) are the two repeatable Bangla-linked patterns; the first is an agent behaviour, the second a translation-fidelity issue.
- **With a free reply language, gemma4:e4b answered a Bangla task in Vietnamese once**, and in English 10 times; with the forced-Bangla instruction (C6) all 90 answers were Bangla.
