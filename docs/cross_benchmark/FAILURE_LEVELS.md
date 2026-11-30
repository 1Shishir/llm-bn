# Failure levels: where in the agent pipeline a task fails

Date: 2026-11-20. One ladder for all benchmarks (τ²-bench, WorkBench, TheAgentCompany, OfficeBench). A failed run gets the **first level at which it could no longer reach the correct end state**. Not the last visible error. This merges the 11 "first failure point" labels and the 7-step decision tree in `docs/teammate_instructions/failure_analysis_pipeline.md` into 8 levels.

## 1. The levels

| Level | Name | Question that decides it | Typical evidence | Old labels it absorbs |
|---|---|---|---|---|
| **L0** | Not an agent failure (task / simulator / grader / infra) | Was the task, the simulated user, the translation or the grader valid? | user sim sends STOP early, changes budget or name; translation drops a constraint; grader needs an English keyword; env crash | Bangla user-simulator error, Translation error, Tool/environment failure, scorer artifact |
| **L1** | Instruction understanding | Did the agent restate or act on the right goal? | answers a different request; ignores half of a compound request | Instruction understanding |
| **L2** | Grounding | Did it resolve the right entity, slot and constraint (who, which, how many, which date)? | "nadia" used as an email; wrote when the task required no change; internal ID used as a name | Entity or slot grounding, Task constraint preservation |
| **L3** | Planning | Are the steps, branch and completeness right? | took the wrong branch of an if/else; missing write in a multi-write task; extra writes; never acted | Planning |
| **L4** | Tool selection | Right tool, and does it exist? | tool not in the toolset; read tool where a write was needed | Tool selection |
| **L5** | Tool-argument construction | Right tool, right parameters? | wrong time, wrong ID, wrong enum | Tool-argument construction |
| **L6** | Execution and recovery | Right call, tool or env errored: did the agent recover? | tool error, malformed call, timeout, no retry | Tool execution |
| **L7** | Verification and termination | Did it check the end state and finish the last required write? | stops after lookup; claims done, never wrote; partial compound task | Result verification, Premature termination, Final response only |

Order matters. L0 is checked first, so a wrong tool call that was caused by a corrupted simulated user is L0, not L4. After L0, go up the ladder and stop at the first "no". Add one **modifier** after the level, a cause tag: `bangla-specific`, `general-weakness` or `noise`. The level says where, the tag says whether it matters for the paper.

## 2. Evidence by level

### WorkBench (this run set: 3 models, 90 tasks, EN C0 and BN C6): 179 failed runs, rule-based
The level comes from comparing the run's final state with the expected state (`scripts/` classifier in the session scratchpad; deterministic, no LLM). Reads were not treated as errors.

| Level | Failed runs | Share | What it looks like |
|---|---|---|---|
| L5 Argument | 66 | 37% | dates and times (event_start 15, plot time_min/max 21, due_date 9), plot_type 8, wrong event/customer ID 9 |
| L3 Planning | 45 | 25% | no write attempted 13, extra writes 19, missing write in multi-write 13 |
| L7 Verification/termination | 25 | 14% | looked things up, then ended with no write |
| L2 Grounding / constraint | 20 | 11% | wrote when the task required no change |
| L6 Execution | 15 | 8% | tool or harness error (gpt-oss 14 of 15) |
| L4 Selection | 8 | 4% | invalid or unknown tool (5), wrong tool (3) |

English and Bangla have nearly the same stage mix (EN 85 failures, BN 94). Per model: gemma4:31b 33, e4b 67, gpt-oss 79. **No level is Bangla-specific in WorkBench.**

Three argument patterns account for most of L5:
1. **Name left unresolved** (email:41 "forward … to nadia" → recipient="nadia" instead of nadia.moreau@atlas.com; 16 forward_email + 2 send_email). This is really L2 grounding: the agent never ran the contact lookup.
2. **Date and time arithmetic** (calendar:63 "first free slot from tomorrow" → 11:00 instead of 13:00; analytics:69 off-by-one on both ends of the window; multi_domain:120 "next Friday" → 2023-12-01 instead of 12-08). Relative-date reasoning against the fixed "today" of the benchmark.
3. **Wrong branch of a conditional** (multi_domain:76: carlos had no overdue tasks, the agent sent the overdue email, 4 argument diffs, one root cause at L3).

### τ²-bench: 66 labelled EN-pass/BN-fail cases (gemma 40, gpt-oss 26)
Surface label → level, then split by cause:

| Level | Cases | of which L0 cause (user sim / translation) |
|---|---|---|
| L7 Premature termination, verification, final response | 17 | 13 |
| L2 Entity grounding, constraint preservation | 19 | 14 (7 + 7) |
| L3 Planning | 11 | 4 |
| L4 Tool selection | 7 | 1 |
| L5 Argument | 6 | 0 |
| L1 Understanding | 3 | 2 |
| Unclear | 3 | 2 |

Cause tags: 35 Bangla user-simulator error (53%), 21 general model weakness, 8 genuine Bangla agent failure, 1 translation. So **about half of the "failed at L2/L7" cases are actually L0**: the agent was following a user that had already been corrupted. Of the 31 agent-side cases, L3 (7), L4 (6), L5 (6) and L2 (5) dominate; the 8 genuine Bangla cases sit at L4 (3), L2 (2), L1 (1), L3 (1), L5 (1).

### TheAgentCompany: 8 labelled cases
L7 3 (T03 install-go, T04 pm-notification, T06 grade-exam), L3 2 (T05, T08), L5 1 (T02), L6 1 (T07), L0 1 (T01 English keyword needed from a Bangla NPC). Cause tags: 3 noise, 3 general, 1 tool/env, 1 translation, 0 genuine Bangla.

## 2b. Deep read (2026-11-20)

### WorkBench, gemma4:e4b: all 67 failed traces read (EN 31, BN 36)
Only e4b has local traces; the 31b and gpt-oss traces are not on disk, so their levels above stay rule-based. Reading changed the rule-based labels in these ways:

| Finding | Runs | Level it really is | EN vs BN |
|---|---|---|---|
| **Asked the user for information a tool could supply** (email address of "Jinsoo", the year of "Dec 4", an end date for "since Sept 24", "who has the fewest tasks") with no tool call at all. The rule-based label "no action taken" was L3; it is **L2 grounding: lookup not attempted** | 11 | L2 | EN 6, BN 5 |
| **"First free slot" guessed, never looked up**: every one of the 8 failed `create_event` calls uses `event_start` 09:00:00; 7 of 8 never called `calendar.search_events`. The 6 passing `create_event` calls never use 09:00 | 8 | L3 (missing lookup step), rule-based said L5 | EN 4, BN 4 |
| **Filter dropped on a bulk change**: searched without the person or date filter and changed everything returned (deleted all Olga/sync-up meetings including past ones; moved all of anaya's, Carlos's, Jinsoo's tasks; "remove Nadia's qualified customers" searched all customers) | 14 | L2 constraint preservation (rule-based said L3) | EN 5, BN 9 |
| **Conditional not evaluated**: tasks whose condition is false (expected no change) were executed anyway, or the wrong branch was run | 8 | L3 | EN 3, BN 5 |
| **Partial list handled**: listed 6 leads, deleted 3 or 5; or sent the email and skipped the deletes | 4 | L3 / L7 | EN 2, BN 2 |
| **Stopped after an empty search**: the query was the literal title ("Quarterly Sales Review Meeting", "project checkpoint meeting"); no retry with a broader query | 5 | L7 (the cause is L5, search argument too literal) | EN 2, BN 3 |
| **Bare name used as recipient**: "nadia", "olga", "santiago" passed to `forward_email`, tool says "Invalid recipient", agent asks the user instead of calling `find_email_address` | 5 | L2 | EN 4, BN 1 |
| **Wrong event picked from a correct search** ("first meeting" took the first returned instead of the earliest; "next meeting" with fatima picked the wrong ID). No ID was invented: 0 of the write IDs were absent from earlier tool output, and 0 in passing runs | 4 | L3 (ordering and date reasoning) | EN 2, BN 2 |
| **Plot type**: "distribution" must be `histogram`; EN chose `bar`, BN chose `line` | 2 | L5 | both |
| **"since X" window**: BN used end date = start date (2023-09-24 to 2023-09-24); "last 4 weeks" shifted by a day | 3 | L5 | mostly BN |
| **"আগামী শুক্রবার" (next/coming Friday)**: BN 0 of 3 correct (all 2023-12-01, tomorrow); EN 3 of 3 correct (2023-12-08). Same task, same model | 3 | L1/L5; candidate **Bangla-specific**, possibly an ambiguity in the Bangla translation (n = 3, one model) | BN only |

Net effect on the WorkBench picture: the tool calls are almost always well-formed. Failures are about **what the agent looked up before acting** (L2/L3). The e4b trace read supports levels L2 and L3 as the main failure points and shows that L5 is over-counted by the final-state rule. The only Bangla-only pattern found is the "next Friday" mapping; BN also loses the filter on bulk changes more often (9 vs 5), which is small-n and not significant.

### τ²-bench: automated signals on all 513 failed runs (both-fail included)
Signal from `analysis/tau2/fa_signals.py`, mapped to levels:

| Signal | Level | gemma EN / BN | gpt-oss EN / BN |
|---|---|---|---|
| Simulator ended before the agent acted | L0 | 30 / **50** | 3 / 5 |
| Required write never called | L3 / L7 | 43 / 40 | 34 / **66** |
| Write called with wrong arguments | L5 | 24 / 26 | 27 / 34 |
| User-side device action never done | L0 or L7 (agent did not drive the user) | 24 / 26 | 17 / 18 |
| Extra or wrong change in database | L2 / L3 | 4 / 9 | 10 / 9 |
| Required information not told, out of steps, device state not reached | L7 / L6 | 4 / 2 | 4 / 6 |

Reading: gemma's excess Bangla failures come from L0 (early simulator stop, +20 runs); gpt-oss's come from L3/L7 (write never called, +32 runs in BN) and not from L0. The two models fail at different levels, so no single Bangla level exists for τ².

## 3. What this says

1. **The common failure point is the boundary between "understood" and "acted": L2, L3, L5.** In WorkBench 73% of failures are L2/L3/L5; in τ² the agent-side cases are the same three plus tool selection.
2. **The first failing level is usually not the visible one.** Tool-argument errors are often unresolved grounding (names → emails) or a wrong branch (planning). Rule-based "final call" labelling over-counts L5.
3. **Bangla affects the level L0 more than any agent level.** The simulated counterpart, not the model, is where Bangla runs break first in τ² and TAC. WorkBench (no simulator) shows no shift in any level.
4. **Model size changes where failures land**: gemma4:31b fails rarely and mostly at L5; e4b and gpt-oss add L3/L7 (stops after lookup) and gpt-oss adds L6 (14 of its 15 execution errors).

## 4. Solutions per level

| Level | Fix | Where to apply |
|---|---|---|
| L0 | Validate the simulator before blaming the agent: reject runs where the user emits STOP before the final required write; freeze names, IDs and budgets as protected tokens in Bangla user prompts; make graders language-neutral (accept Bangla keywords and digits) | `docs/tau2/REGRADE_REPORT.md` regrade; TAC grader keywords |
| L1 | Echo-back step: the agent restates goal and constraints in one line before acting; for compound tasks list the sub-goals | system prompt |
| L2 | Mandatory lookup before any call that needs an ID or email (`search_*` first); a "never pass a bare name" rule; never ask the user for what a tool can supply (address, year, end date); when changing "all X of person P", the search must carry the person and date filter and the list must be re-checked against the task wording before the first write; "no change needed" check before writing | system prompt + tool-call validator that rejects `recipient` without `@` |
| L3 | "First free slot" and similar need a calendar search before `create_event` (never default to 09:00); sort search results before taking "first"/"next"; process every item in a bulk list; write the condition result explicitly (checked → true/false) before the branch; plan lists all required writes; count writes against the plan | prompt or planner step |
| L4 | Restrict the tool list per task domain; reject unknown tool names with a message listing valid ones | harness |
| L5 | Give "today" and weekday in the prompt with a worked example for relative dates ("next Friday", "since"); use a date helper; validate enums (plot_type) against the schema | harness + tool schemas |
| L6 | Retry with the tool's error text; differentiate harness failure from agent failure (gpt-oss) and rerun harness failures | harness |
| L7 | Final checklist: "which writes are still pending?"; do not accept an end turn after a read-only trace when the task wording is an action | prompt or harness stop hook |

## 5. Limits

- WorkBench levels in section 2 are rule-based from final states. Section 2b is a hand read of the 67 e4b traces only (single reader; category counts there are hand tallies, except the ones backed by a script: unseen IDs, 09:00 slots, bare recipients, asks-first, more writes than expected). The 31b and gpt-oss traces are not on disk.
- τ² 2b levels are automated signals, not read traces. L2 versus L5 for names was split by judgement on the sample, not for all 179.
- τ² and TAC levels are the earlier labels remapped (single annotator, 14 of 47 double-labelled); only EN-pass/BN-fail cases are labelled, so EN-fail/BN-fail (general difficulty) is not yet levelled for τ² and TAC.
- OfficeBench was not re-levelled here.
- One run per cell.

## 6. L5 and L7 sub-categories (2026-11-20)

Scope: only runs whose first failing level is L5 or L7. τ²: gemma4:31b, e4b, gpt-oss, EN and BN, all failed runs (one per task, latest run). WorkBench: L5 from final-state argument diffs for all three models; L7 from the hand-read e4b traces. Labels follow ToolScan / BFCL (argument value, name, type, extra, missing) and BabelArena / Atla (premature stop, wrong action, terminal vs recovered).

### L5 Tool-argument construction (τ² 104 runs; WorkBench 93 differing arguments)
| Sub-category | τ² (runs) | WorkBench (diffs) | Signal |
|---|---|---|---|
| L5.1 Date/time value wrong | 41 (31b 9→11 EN→BN, oss 8→13) | EN 13 → BN 32 (31b 4→9, e4b 3→13, oss 6→10) | BN > EN in every model, both benchmarks |
| L5.2 Enum / text value wrong | 49 (banking 42, mostly `apply_for_credit_card`) | plot type or field 8 | task-specific, one tool dominates |
| L5.3 Identifier wrong (record, reservation, order) | 24 (retail 14, airline 8) | record id 9 | picked wrong item from correct lookup |
| L5.4 Extra / unexpected argument | 24 (oss 14, 31b 6, e4b 4) | – | schema discipline, gpt-oss highest |
| L5.5 Recipient left as bare name | – | EN 17, BN 8 (e4b 7/2, oss 9/5, 31b 1/1) | EN > BN; fixed by `find_email_address` |
| L5.6 Number, list, boolean | 19 | – | small |

### L7 Verification / termination (τ² 198 runs plus 93 where the agent never got the user to act)
| Sub-category | 31b | e4b | oss | Signal |
|---|---|---|---|---|
| L7.1 Transferred to human instead of doing the write | 63 | 16 | 44 | 62% of all L7; 31b 79% of its L7; EN ≈ BN |
| L7.2 Did a different write than the required one | 3 | 0 | 34 | gpt-oss specific (wrong action) |
| L7.3 No write; user stopped after lookups or talk | 9 | 2 | 16 | agent never decided to act |
| L7.4 Ended on a question (waiting for confirmation) | 4 | 3 | 0 | small |
| L7.5 User asked for human / sim transferred first | 1 | 1 | 2 | small, closest to L0 |
| L7.6 Device action never done (telecom 80, banking discoverable tools 13) | 49 | 9 | 35 | agent did not drive the user to act |

WorkBench e4b L7 (13 runs): empty search accepted without retry 5 (query too literal), search result misjudged (past vs future, today's meeting) 4, reported or asked instead of acting 4.

### Caveats
- τ² L7.1 is "agent called a transfer tool and the required write was never made". I did not read the 123 traces; some transfers may be policy-correct with an unfair grader, and the user-simulator share is unknown.
- L5.2 is dominated by one tool (`apply_for_credit_card`, 20 runs).
- WorkBench L5 counts are differing arguments, not runs; e4b is the only model with traces behind L7.

## 7. Third tier: sub-categories above 30% split further (τ², 2026-11-20)

Parents above 30% of their level in at least one model/language cell: L5.1 date/time, L5.2 enum/text, L7.1 transfer, L7.6 device action never done. Source: argument diffs and message text of the failed τ² runs (31b, e4b, gpt-oss; EN and BN; one run per task). Literature used for the reason names: relative-date / "now"-anchor errors ([Cronofy](https://www.cronofy.com/blog/why-llms-get-dates-and-times-wrong), [temporal reasoning failures](https://tianpan.co/blog/2026/03/16/temporal-reasoning-failures-production-ai-systems)); escalation after failed troubleshooting and user-demanded transfers in τ²-bench ([τ²-bench](https://arxiv.org/pdf/2506.07982)).

**Correction.** Section 6 counted 41 τ² runs as L5.1 date/time because the rule treated any argument that contained a date string, such as the whole `flights` list, as a date error. Walking the nested arguments leaves 20 runs with a genuine date or time difference (11 wrong "now", 9 flight date or DOB). The rest of the old L5.1 count belongs to L5.2 (wrong flight option).

### L5, 104 runs (share of L5)
| Parent | Level-3 reason | Runs | % of L5 | Tasks |
|---|---|---|---|---|
| L5.1 Date/time | Wrong "now": agent invented the verification time (banking `log_verification`, 12:00 in the model's own clock instead of the benchmark time) | 11 | 10.6 | 7 |
| L5.1 Date/time | Wrong or missing flight date, later leg date missing or copied, wrong DOB | 9 | 8.7 | 6 |
| L5.2 Enum/text | Wrong flight option or fare (origin, destination, flight number, price) | 21 | 20.2 | 11 |
| L5.2 Enum/text | Wrong product tier from the knowledge base (Silver for Gold, Diamond for Platinum) | 18 | 17.3 | 7 |
| L5.2 Enum/text | Wrong reason or summary code on transfer or cancel | 18 | 17.3 | 7 |
| L5.2 Enum/text | Wrong discoverable-tool arguments, payment method, flag/cabin, amount | 6 | 5.8 | – |
| L5.3 Identifier | Wrong record ID (reservation, order or item chosen among several) | 16 | 15.4 | 14 |
| – | Other | 5 | 4.8 | 3 |

### L7.1 Transfer to human, 123 runs (share of L7.1)
| Level-3 reason | 31b EN | 31b BN | e4b EN | e4b BN | oss EN | oss BN | Total | % |
|---|---|---|---|---|---|---|---|---|
| User asked for a human (banking 33) | 7 | 13 | 6 | 2 | 4 | 13 | 45 | 36.6 |
| Gave up after generic troubleshooting, never applied the required fix (telecom, roaming or refuel) | 22 | 13 | 0 | 0 | 3 | 3 | 41 | 33.3 |
| Said it lacks a tool or could not verify (retail 13, airline 6) | 3 | 4 | 6 | 0 | 2 | 5 | 20 | 16.3 |
| Stalled (identity/ID or other), then transferred | 0 | 1 | 2 | 0 | 4 | 10 | 17 | 13.8 |

### L7.6 Device action never done, 93 runs
| Level-3 reason | Runs | % |
|---|---|---|
| Telecom: agent never instructed the action | 29 | 31.2 |
| Telecom: agent partly instructed it | 27 | 29.0 |
| Telecom: agent mentioned it, user never did it | 24 | 25.8 |
| Banking: required `apply_for_credit_card` or similar never made | 13 | 14.0 |

### Caveats
- Reason labels in L7.1 and L7.6 are rule-based (keyword and domain rules), not read traces. "User asked for a human" can be a user-simulator behaviour and then belongs near L0.
- "Mentioned" in L7.6 is a keyword match on the agent's text, so it over- and under-counts.
- e4b has 7 L5 and 31 L7 runs; its columns are indicative only.

## 8. Numbered failure tree (level 1 to 3)

Numbers: tier 1 = level (0 to 7), tier 2 = sub-category, tier 3 = reason. Percentages are shares of the parent in τ² (T) unless marked WorkBench (W, e4b hand read). Tier 3 exists only where the parent was above 30% in some cell. "Bare name as recipient" is now 2.3 (it was L5.5 in section 6).

```
0 Not an agent failure
  0.1 Simulator ended before the agent acted (T)
  0.2 Translation or localization error
  0.3 Grader artifact (English keyword, Bengali digits)
1 Instruction understanding
  1.1 Phrase misread: "next Friday", "distribution" as plot type, "since X" window (W)
2 Grounding
  2.1 Asked the user for what a tool could supply (W 11 of 67)
  2.2 Filter dropped on a bulk change (W 14 of 67)
  2.3 Bare name used as recipient, no lookup (W)
  2.4 Extra or wrong change in the database (T)
3 Planning
  3.1 "First free slot" guessed, no calendar search (W 8)
  3.2 Conditional not evaluated or wrong branch (W 8)
  3.3 Partial list processed (W 4)
  3.4 Wrong item picked from a correct search, ordering (W 4)
4 Tool selection
  4.1 Invalid or unknown tool
  4.2 Wrong tool
5 Tool-argument construction (T 104 runs)
  5.1 Date/time
    5.1.1 Wrong "now", agent invented the current time ... 10.6%
    5.1.2 Wrong or missing flight date, later leg date, DOB ... 8.7%
  5.2 Enum/text
    5.2.1 Wrong flight option or fare ... 20.2%
    5.2.2 Wrong product tier from the knowledge base ... 17.3%
    5.2.3 Wrong reason code on transfer or cancel ... 17.3%
    5.2.4 Other: payment method, flag, amount, discoverable-tool args ... 5.8%
  5.3 Identifier
    5.3.1 Wrong record chosen among several ... 15.4%
  5.4 Extra or unexpected argument (T 24 runs)
6 Execution and recovery
  6.1 Tool or harness error, no recovery (gpt-oss)
  6.2 Out of steps, or device state not reached
7 Verification and termination
  7.1 Transfer to human instead of the write (T 123 runs)
    7.1.1 User asked for a human ... 36.6%
    7.1.2 Gave up after generic troubleshooting (telecom) ... 33.3%
    7.1.3 Said it lacks a tool or could not verify ... 16.3%
    7.1.4 Stalled on identity or ID, then transferred ... 13.8%
  7.2 Did a different write than required (gpt-oss 34, 31b 3)
  7.3 No write attempted, user stopped after lookups (27)
  7.4 Ended on a question (7)
  7.5 Stopped after lookup (W 13)
    7.5.1 Empty search accepted, no retry (5)
    7.5.2 Results misjudged, past vs future (4)
    7.5.3 Reported or asked instead of acting (4)
  7.6 Device action never done (T 93 runs)
    7.6.1 Agent never instructed it ... 31.2%
    7.6.2 Agent partly instructed it ... 29.0%
    7.6.3 Agent instructed, user never did it ... 25.8%
    7.6.4 Banking write never made ... 14.0%
```

## 9. Depth 4 (2026-11-20)

Rule: split depth-3 nodes above 8% of the 315 depth-3 runs. **Correction first:** the keyword list used to decide "agent mentioned the device action" in section 7 had a wrong tool name for data saver, so mentions were under-counted. Fixed counts for 7.6: 7.6.1 25 (was 29), 7.6.2 24 (was 27), 7.6.3 31 (was 24), 7.6.4 13. The four nodes at or above 8% are now 7.1.1 (14.3%), 7.1.2 (13.0%), 7.6.3 (9.8%) and 7.6.1 (7.9%, kept as the fourth since it rounds to 8). 7.6.2 is 7.6% and not split here.

```
7.1.1 User asked for a human (45)
  7.1.1.1 Banking: KB procedure found, discoverable user tool never given or called ... 19  42.2%
  7.1.1.2 Escalation after a stall in retail, airline or telecom ....................... 12  26.7%
  7.1.1.3 Banking: agent-side discoverable tool never unlocked or called ................  9  20.0%  (7 of 9 tasks expect a transfer)
  7.1.1.4 Banking: identity verification or update write never done .....................  5  11.1%
7.1.2 Gave up after generic troubleshooting, telecom (41)
  7.1.2.1 Roaming fault never diagnosed (agent never raised roaming) ..................... 24  58.5%
  7.1.2.2 Data plan exhausted, refuel never diagnosed or done ............................. 14  34.1%
  7.1.2.3 Roaming raised in text but the fix was not applied ..............................  3   7.3%
7.6.3 Agent instructed the device action, user never did it (31; oss 22, 31b 9)
  7.6.3.1 VPN or network-mode action ..................................................... 10  24.4%
  7.6.3.2 Roaming toggle ..................................................................  8  19.5%
  7.6.3.3 Data-saver toggle ...............................................................  7  17.1%
  7.6.3.4 APN, SIM or reboot ..............................................................  6  14.6%
  7.6.3.5 App permission .................................................................  5  12.2%
  7.6.3.6 Wi-Fi calling, airplane mode or data toggle ....................................  5  12.2%
7.6.1 Agent never instructed the device action (25; 31b 22, oss 3)
  7.6.1.1 Roaming toggle ................................................................. 12  36.4%
  7.6.1.2 Data-saver toggle ...............................................................  6  18.2%
  7.6.1.3 VPN or network-mode action ......................................................  6  18.2%
  7.6.1.4 APN, SIM or reboot ..............................................................  5  15.2%
  7.6.1.5 App permission .................................................................  4  12.1%
```

Notes: 7.6.x percentages are shares of action mentions (a run can miss several actions). 7.1.2 shares are of runs. By model: 7.1.2.1 and 7.1.2.3 are 31b 26 and oss 1 together; 7.1.2.2 is 31b 9, oss 5. In 7.6.2 (partial instruction) 17 of 24 runs are the Hard persona, against 7 of 25 in 7.6.1. Labels are rule-based (domain, missing-action names and keyword matches on the agent's text), not read traces; "mentioned" is a keyword match.
