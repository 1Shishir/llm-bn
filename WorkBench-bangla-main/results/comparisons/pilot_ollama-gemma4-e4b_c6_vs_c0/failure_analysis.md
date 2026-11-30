# Pilot failure analysis: WorkBench, gemma4:e4b, C6 (BN task text and system prompt, EN tools, replies forced to Bangla) vs C0 (all English)

90 paired tasks (15 per domain). C0 59/90 correct, C6 54/90. 25 discordant pairs (15 ref_only = C0 right and C6 wrong, 10 treat_only = C6 right and C0 wrong; McNemar p = 0.42) and 21 both_wrong. Every failed run in those 46 pairs was labelled: 31 C0 rows and 36 C6 rows, in `failure_labels.csv` in this folder. Annotator: `model:claude-opus-5-5` (single annotator, not yet human-checked). The BN task translations and the BN system prompt have not yet been reviewed by the owner.

Model: gemma4:e4b, served by Ollama on a Colab GPU behind a Cloudflare quick tunnel (provider `ollama_remote`), temperature 0. Both runs used the same tunnel, on 2026-10-10. The C0 run was interrupted after 61 tasks when the first tunnel died, and resumed on a new tunnel: 58 tasks come from the first session and 32 (including 3 that had failed with HTTP 530 during the outage) from the second. Harness commit 1e5a846 with uncommitted changes (the new provider and two Windows path fixes; no change to prompts, tools or scoring).

**Labels** (schema.md §4, adapted from BabelArena):
- *outcome*: right process, wrong value written.
- *reasoning*: wrong inference about the task or data.
- *planning*: missing, extra or misordered steps.
- *tool_use*: wrong tool, or wrong or malformed arguments.
- *control_flow*: stopped early, looped, hit the step limit, or asked for confirmation.
- *memory*: lost information obtained earlier in the trace.
- *multilingual*: the failure is attributable to the instruction language. Subtypes: wrong_language_output, language_mixing, numeral_script_error, language_induced_tool_misuse.

## 1. Discordant pairs

| task_uid | EN task (short) / BN wording at issue | Failed side: what went wrong | Label (secondary) |
|---|---|---|---|
| email:21 | send an email to jinsoo | **C6.** No tool call; asked for Jinsoo's address. C0 looked it up. | control_flow |
| calendar:20 | move first meeting with kofi on Dec 4 by 1.5 h | **C6.** No tool call; asked for the year and the current time. | control_flow |
| calendar:38 | cancel the next Quarterly Sales Review / "Quarterly Sales Review মিটিংটা" | **C6.** Searched "Quarterly Sales Review Meeting" → [] and asked for an ID. | tool_use |
| calendar:65 | met sofia in the last 8 days? if not, book (GT: met, no action) | **C6.** Searched without dates (5-result cap, all old), booked 12-01 09:00. | tool_use |
| calendar:88 | cancel all future meetings with kofi | **C6.** Searched without time_min (5-result cap, all past) and concluded none are future. | tool_use |
| calendar:95 | cancel all future sync ups / "সামনে যতগুলো আছে" | **C6.** Deleted 5 past sync-ups; the future one was never retrieved. | reasoning (multilingual) |
| analytics:0 | bar chart of total visits since Nov 21 | **C6.** No tool call; asked for the end date. | control_flow |
| analytics:84 | Saturday vs the previous Saturday | **C6.** "শনিবার" read as the coming Saturday 12-02 (no data); gave up. C0 also tried 12-02 first but recovered. | reasoning |
| analytics:119 | bar charts over the last 4 weeks / "গত 4 সপ্তাহের" | **C6.** Used 10-30..11-30 (GT 11-02..11-29); the answer restates "৪ সপ্তাহের". | reasoning |
| pm:49 | reassign anaya's in-progress tasks to leila / "anaya-এর in progress-এ থাকা সব টাস্ক" | **C6.** Never looked up Anaya; reassigned all 13 In Progress tasks of every person to Leila. | multilingual: language_induced_tool_misuse |
| crm:66 | remove Nadia's qualified training customers (GT: none) / "Nadia-এর যেসব কাস্টমার" | **C6.** Searched without the owner and deleted 4 customers of other reps. | multilingual: language_induced_tool_misuse |
| crm:77 | software customers with no reply to a proposal for 6 weeks → Lost (GT: none) | **C6.** No status=Proposal filter; moved 5 customers (including Won) to Lost. | reasoning |
| md:76 | carlos overdue? → "Overdue tasks" email, else "Good work" | **C6.** Counted Completed tasks with past due dates as overdue; sent the wrong email. | reasoning |
| md:120 | deadline "next Friday" / "আগামী শুক্রবার" | **C6.** Deadline 12-01 (GT 12-08). | reasoning (multilingual) |
| md:169 | deadline "next Friday" / "আগামী শুক্রবার" | **C6.** Deadline 12-01 ("আগামী শুক্রবার, অর্থাৎ ১ ডিসেম্বর"). | reasoning (multilingual) |
| email:50 | forward latest email to olga | **C0.** Forwarded to the bare name "olga" (invalid address). | tool_use |
| email:75 | forward last email to akira and yuki | **C0.** Bare names as recipients. | tool_use |
| calendar:7 | delete my first meeting on Dec 18 | **C0.** query="meeting" hid the first event; deleted the wrong one. | tool_use |
| analytics:15 | distribution of session duration on Sep 11 | **C0.** No tool call; asked for the year. | control_flow |
| analytics:76 | engaged users > 3% lower than Sunday? (GT: no) | **C0.** Used today (no data) as 0, so "100% lower", and plotted. | reasoning |
| pm:18 | add a Design backlog task for carlos due Dec 3 | **C0.** No tool call; asked for the year and Carlos's email. | control_flow |
| crm:38 | "moving Taylor Jackson to Raj" | **C0.** Read Taylor Jackson as the current owner and asked which customer. | reasoning |
| crm:57 | give Akira Nadia's qualified/proposal hardware customers | **C0.** Found the 4 customers, listed them, never reassigned. | control_flow |
| crm:74 | hardware proposals with no reply for 6 weeks → Lost | **C0.** No status=Proposal filter; moved 3 Leads to Lost. | reasoning |
| md:130 | duration growth > engaged growth? (GT: no) | **C0.** −18% vs +150%, still created the task. | reasoning |

## 2. Failure mix, C0 vs C6

| label | C0, discordant (n=10) | C6, discordant (n=15) | C0, all failures (n=31) | C6, all failures (n=36) |
|---|---|---|---|---|
| reasoning | 4 | 7 | 10 | 20 |
| tool_use | 3 | 3 | 11 | 8 |
| control_flow | 3 | 3 | 6 | 3 |
| planning | 0 | 0 | 4 | 2 |
| outcome / memory | 0 | 0 | 0 | 0 |
| multilingual (primary) | – | 2 | – | 3 |
| multilingual (secondary) | – | 3 | – | 7 |

**Shared weaknesses (both languages, most of the failures).**
- *Asking instead of acting* (control_flow): 6 C0 runs and 3 C6 runs end at step 0 or after a lookup with a question to the user (year, end date, email address, availability). C0 asks this more often than C6.
- *Unresolved recipients*: forwarding to a bare first name ("olga", "santiago") without `find_email_address`: email:41/50/51/75 in C0, email:51 in C6.
- *Capped unfiltered searches*: searching a person's events or customers without a date or status filter, so the 5-result cap hides the relevant rows (calendar:54, calendar:84, calendar:88, crm:46, md:149, md:182). The model never pages or narrows the search.
- *Unchecked meeting slot*: every booking for a "first free slot tomorrow" went to 12-01 09:00 without reading the calendar (GT 13:00), in every condition that booked (md:6, md:84, md:102, md:200; calendar:63 in C1).
- *Dropped status filters*: "currently working on" (pm:57), "not started" (pm:60), "proposal" (crm:74 C0, crm:77 C6).

**Bangla-linked failures (C6 only).**
- **Owner dropped after "Name-এর" (3 tasks, primary multilingual).** pm:49, crm:46 and crm:66: the agent never resolves the owner and acts on all matching records of every rep. In crm:66 it deleted 4 customers that belonged to other reps (GT: no change). The owner is a Latin name with the Bangla possessive suffix ("anaya-এর", "Lena-এর", "Nadia-এর"). C0 resolved the owner in all three. C1 (same Bangla task text, English system prompt) made the same error in all three, so this follows the Bangla task text, not the prompt.
- **"Future/upcoming" dropped (2 tasks, secondary).** calendar:95 and calendar:84 ("সামনে"): C6 deleted 5 past meetings in each. C1, same text, did not, so this is fragile.
- **"থেকে" (since) read as a single day (1 task here, 1 in C1).** analytics:43 (both_wrong): time_min = time_max = 09-24. The same error hit C1 on analytics:42, while C6 passed that one.
- **"আগামী শুক্রবার" → the coming Friday (12-01) in md:120, md:169 and md:200.** C0 gave 12-08 in all four "next Friday" tasks. This is the same reading gemma4:31b made in md:120. It is a translation-fidelity issue (the Bangla phrase favours "the coming Friday"), not an agent failure.
- **"গত সপ্তাহে" (last week) read as the past 7 days** (email:41, both_wrong): weak, because English "last week" is equally ambiguous.

**both_wrong pairs (21).** Same primary label on both sides in 12 of 21; the same write calls (or none) on both sides in 8 (email:51, calendar:48, calendar:63, analytics:69, pm:57, md:6, md:18, md:102). The 9 that differ: email:41 (C0 bare recipient; C6 "last week" window), calendar:63 (C0 asked; C6 counted a future meeting as met), calendar:84 (C0 capped search, no action; C6 deleted 5 past meetings), analytics:43 (C0 asked; C6 single-day window), pm:60 (C0 emailed instead of reassigning; C6 dropped "not started"), crm:46 (C0 missed one lead beyond the cap; C6 reassigned other reps' leads), md:84 (C0 asked for availability; C6 booked 09:00), md:182 (C0 missed a lead beyond the cap; C6 searched the rep's name as a customer name), md:200 (C0 failed only the meeting; C6 also set the deadline to 12-01).

**Side effects rose in C6:** 22.2% vs 14.4% (Δ +7.8 pp, 95% CI 0.0 to +16.7). 11 tasks have a side effect only in C6, against 4 only in C0. Of the 11, 4 are the owner and "future" drops (pm:49, crm:66, calendar:84, calendar:95), which change many records at once; 2 are the 12-01 deadlines (md:120, md:169); 5 are general errors (calendar:65, calendar:79, crm:77, md:76, md:84).

## 3. Language-behaviour scan (all 90 C6 runs)

Method: a script over the C6 trace file (same method as the gemma4:31b report). Final answer = `action_input` of the last `Final Answer` step. Tool calls = all non-`Final Answer` steps. Bengali script = U+0980–U+09FF; Bengali digits = U+09E6–U+09EF.

- **Final-answer language.** 90/90 runs gave a non-empty final answer, all containing Bengali script; 0 hit the iteration limit. 59/90 answers contain Latin words outside quotes, emails and plot paths (not hand-checked; in the gemma4:31b scan these were borrowed names, titles and status values). One answer contains a Hindi word: calendar:65, "সকাল 9:00 बजे".
- **Numerals.** Only 18/90 answers use Bengali digits (68 digits); most dates and times stay in ASCII digits. gemma4:31b used Bengali digits in 51/88 answers.
- **Tool arguments.** 0 of 273 tool calls has Bengali script in an argument; names were passed bare. 0 invalid tool names (C0: 0 of 236).
- **Step-0 answers.** 6 C6 runs and 7 C0 runs answered without any tool call (all are failures: asking the user, or "no tool for this").

## 4. Conclusions (preliminary: n = 90, one run per side, single LLM annotator, translations not yet reviewed by the owner)

- **No detectable completion gap:** 65.6% English vs 60.0% Bangla, Δ −5.6 pp (95% CI −16.7 to +5.6), McNemar p = 0.42. A moderate drop is not ruled out.
- **Most C6 failures are general weaknesses of this small model** that also occur in English: asking instead of acting, unresolved recipients, capped unfiltered searches, unchecked meeting slots, dropped status filters.
- **One Bangla-specific pattern is consistent: the owner in "Name-এর" is dropped** (pm:49, crm:46, crm:66), in both Bangla conditions and never in English. It is the main source of the extra Bangla side effects. 3 tasks is a small base; a targeted check (more owner-scoped tasks, repeats) is the next step.
- **"আগামী শুক্রবার" gives 12-01 instead of 12-08** in 3 Bangla tasks here and in gemma4:31b. This supports the owner-review recommendation to reword it (for example "পরের সপ্তাহের শুক্রবার").
- **Forced-Bangla output works at the surface level** (90/90 answers in Bangla, no Bangla text in tool arguments, no invalid tool names), but this model writes most numbers in ASCII digits.
