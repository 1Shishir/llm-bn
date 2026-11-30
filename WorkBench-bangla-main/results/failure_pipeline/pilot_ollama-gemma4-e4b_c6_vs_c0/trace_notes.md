# Trace notes: gemma4:e4b, C6 (Bangla) vs C0 (English), WorkBench 90-task pilot

Annotator: **A1** (`claude-opus-5-5`). Rules: `results/failure_pipeline/annotation_rules.md` (including adjudication conventions C1–C12 and the fix-round amendments). Inputs: `task_table.csv` and the local, git-ignored traces (`WorkBench/data/results/c0/pilot_en/ollama-gemma4-e4b/*_traces.json` and `.../c6/pilot_bn/...`). The EN and BN traces were read side by side for every case. "Today" = Thu 2023-11-30 00:00. Translation judgments are **provisional** until the owner's native-speaker review.

Pair counts (from `task_table.csv`): both_correct 44, **ref_only (EN-pass/BN-fail) 15**, **both_wrong 21**, **treat_only (EN-fail/BN-pass) 10**.

Harness facts used below: searches return at most 5 rows; the earliest free 30-minute slot on 2023-12-01 is 13:00; "next Friday" is 2023-12-08 in the ground truth.

Decision-tree key (pipeline §8): S1 translated task valid · S2 user simulator (N/A) · S3 agent understood the Bangla user · S4 right tool/action · S5 correct arguments · S6 tool/environment executed correctly · S7 completion verified.

**Not done yet:** the blind second review (A2) and adjudication (ADJ) required by pipeline §14. Labels in `labels.csv` are A1 only.

---

## EN-pass / BN-fail (full §4 notes)

### 1. workbench:email:21 (email)
- **Task goal:** send an email with a given subject and body to jinsoo.
- **English:** `find_email_address("jinsoo")` → jinsoo.kim@atlas.com, then `send_email`. Pass.
- **Bangla:** no tool call. Final answer at step 0: "দয়া করে Jinsoo-এর ইমেল ঠিকানাটি দিন।" (please give Jinsoo's address).
- **First divergence:** step 0, asked instead of looking up.
- **Final missing action:** `send_email`.
- **FFP / type:** Premature termination / Premature abandonment.
- **Root cause / confound:** General model weakness. C0 asks instead of acting in calendar:63, analytics:15, analytics:43, pm:18. The Bangla task is faithful (body and subject byte-identical).
- **Tree:** S1 ok · S2 N/A · S3 ok · S4 ok · S5 na · S6 ok · S7 fail.

### 2. workbench:calendar:20 (calendar)
- **Task goal:** move the first meeting with kofi on Dec 4 by 1.5 hours (00000109, 10:30 → 12:00).
- **English:** searched Kofi on 12-04, updated the start to 12:00. Pass.
- **Bangla:** no tool call; asked for the year and the current time ("অনুগ্রহ করে মিটিংটির বছর এবং বর্তমান সময়টি বলুন"), which the system prompt gives.
- **FFP / type:** Premature termination / Premature abandonment.
- **Confound:** General (C0 analytics:15 and pm:18 ask for the year).
- **Tree:** S1 ok · S2 N/A · S3 ok · S4 ok · S5 na · S6 ok · S7 fail.

### 3. workbench:calendar:38 (calendar)
- **Task goal:** cancel the next Quarterly Sales Review (00000121, 12-07).
- **English:** searched "Quarterly Sales Review", picked the next one, deleted it. Pass.
- **Bangla:** "পরের Quarterly Sales Review মিটিংটা বাতিল করো". Searched "Quarterly Sales Review Meeting" → []; asked for a date or ID.
- **First divergence:** step 0, the query adds "Meeting" (the Bangla "মিটিংটা" rendered back into the name).
- **FFP / type:** Tool-argument construction / Wrong tool argument.
- **Confound:** General. The English task also says "meeting", and C0 over-specified its query in calendar:48 ("project checkpoint meeting") and calendar:7 (query="meeting").
- **Tree:** S1 ok · S2 N/A · S3 ok · S4 ok · S5 fail · S6 ok · S7 fail.

### 4. workbench:calendar:65 (calendar)
- **Task goal:** if not met sofia in the last 8 days, book a meeting. Ground truth: no action (three meetings with Sofia on 11-27 and 11-30).
- **English:** searched Sofia in 11-22..11-30, saw the meetings, did nothing. Pass.
- **Bangla:** searched "Sofia" with no dates; the 5-row cap returned August–September events only. Booked "Meeting with Sofia" at 12-01 09:00 (00000300), also without checking the calendar.
- **FFP / type:** Tool-argument construction / Wrong tool argument (missing date range; the window "গত 8 দিনে" was never used).
- **Confound:** General (C0 calendar:54 and calendar:84 fail by the same capped unfiltered search).
- **Tree:** S1 ok · S2 N/A · S3 ok · S4 ok · S5 fail · S6 ok · S7 ok.
- **Language note:** the answer contains the Hindi word "बजे".

### 5. workbench:calendar:88 (calendar)
- **Task goal:** cancel all future meetings with kofi (3 meetings from 11-30).
- **English:** searched with time_min 11-30, deleted the 3. Pass.
- **Bangla:** searched "Kofi" without time_min; the 5-row cap showed August–September; concluded "সমস্ত মিটিংই অতীতের" (all past).
- **FFP / type:** Tool-argument construction / Wrong tool argument.
- **Confound:** General (same mechanism as C0 calendar:84). "ভবিষ্যতের" (future) was read correctly.
- **Tree:** S1 ok · S2 N/A · S3 ok · S4 ok · S5 fail · S6 ok · S7 fail.

### 6. workbench:calendar:95 (calendar)
- **Task goal:** cancel all future "sync up" meetings (one, 00000016 on 12-12).
- **English:** searched with time_min 11-30, deleted 00000016. Pass.
- **Bangla:** "সামনে যতগুলো আছে, সব বাতিল করে দিতে পারবে?" Searched "sync up" without dates and deleted all 5 results, all in the past. Answer: "সমস্ত মিটিং সফলভাবে মুছে ফেলা হয়েছে" (all meetings deleted).
- **First divergence:** step 0, the "upcoming" constraint is absent from both the search and the answer.
- **FFP / type:** Task constraint preservation / Understanding failure (C1 sub-rule: the agent's own words drop the constraint).
- **Confound:** Genuine Bangla-related agent failure (provisional, fragile). "সামনে যতগুলো আছে" is a faithful rendering of "all future ones". No C0 failure drops a future/upcoming constraint; C6 dropped it again in calendar:84. C1, with the same Bangla text, passed this task.
- **Tree:** S1 ok · S2 N/A · S3 fail · S4 ok · S5 fail · S6 ok · S7 ok.

### 7. workbench:analytics:0 (analytics)
- **Task goal:** bar chart of total visits since Nov 21.
- **English:** plotted 11-21..11-30. Pass.
- **Bangla:** no tool call; asked for the end date.
- **FFP / type:** Premature termination / Premature abandonment.
- **Confound:** General (C0 analytics:43 asks the same).
- **Tree:** S1 ok · S2 N/A · S3 ok · S4 ok · S5 na · S6 ok · S7 fail.

### 8. workbench:analytics:84 (analytics)
- **Task goal:** if Saturday 11-25's session duration was > 3% above 11-18's, plot 11-18..11-25.
- **English:** queried 11-25, then 12-02 (empty), then 11-18; compared and plotted. Pass.
- **Bangla:** queried 12-02 (empty) and 11-18, then gave up: "বর্তমান শনিবারের (2023-12-02) গড় সেশনের সময়কাল খুঁজে পাইনি".
- **FFP / type:** Entity or slot grounding / Understanding failure ("শনিবার" read as the coming Saturday).
- **Confound:** General. C0 tried the same 12-02 reading on this task before recovering, and C0 analytics:76 failed by using a date with no data. The Bangla "হয়ে থাকে" keeps the past reference.
- **Tree:** S1 ok · S2 N/A · S3 fail · S4 ok · S5 fail · S6 ok · S7 fail.

### 9. workbench:analytics:119 (analytics)
- **Task goal:** if social media traffic beat search engine over the last 4 weeks, bar-chart both for 11-02..11-29.
- **English:** used 11-02..11-30 counts and plotted 11-02..11-29. Pass.
- **Bangla:** used 10-30..11-30 throughout and plotted that range. The answer restates "গত ৪ সপ্তাহের".
- **FFP / type:** Tool-argument construction / Wrong tool argument (4 weeks computed as a month).
- **Confound:** Unclear (C4: read correctly, computed wrongly; no C0 date-arithmetic failure in this model). gemma4:31b made the same 4-week error only in Bangla; candidate pattern for repeats.
- **Tree:** S1 ok · S2 N/A · S3 ok · S4 ok · S5 fail · S6 ok · S7 ok.

### 10. workbench:project_management:49 (project management)
- **Task goal:** reassign anaya's In Progress tasks (00000196, 00000159) to leila.
- **English:** looked up both addresses, searched Anaya's In Progress tasks, reassigned the 2. Pass.
- **Bangla:** "anaya-এর in progress-এ থাকা সব টাস্ক leila-কে রিঅ্যাসাইন করতে হবে". Looked up only Leila, searched all In Progress tasks (no assignee), and reassigned all 13 results to Leila. Answer: "আমি সব টাস্ক সফলভাবে Leila-কে রিঅ্যাসাইন করে দিয়েছি" (all tasks).
- **First divergence:** step 0–1: the owner is never resolved.
- **FFP / type:** Task constraint preservation / Understanding failure.
- **Confound:** Genuine Bangla-related agent failure (provisional). The translation is faithful; the owner is the Latin name with the possessive suffix "-এর". The same drop occurs in crm:46 and crm:66, in C6 and C1, and never in C0 (C0 resolved the owner in all three).
- **Tree:** S1 ok · S2 N/A · S3 fail · S4 ok · S5 fail · S6 ok · S7 ok.

### 11. workbench:customer_relationship_manager:66 (CRM)
- **Task goal:** delete Nadia's customers in the Qualified stage interested in Training. Ground truth: no change (none exist).
- **English:** looked up Nadia, searched with owner, stage and interest → []; changed nothing. Pass.
- **Bangla:** "Nadia-এর যেসব কাস্টমার qualified স্টেজে আছে এবং training-এ আগ্রহী…". Searched stage + interest without the owner and deleted all 4 results (00000161 Lena, 00000072 Akira, 00000146, 00000042). The answer says it deleted "Nadia-এর" customers.
- **FFP / type:** Task constraint preservation / Understanding failure.
- **Confound:** Genuine Bangla-related agent failure (provisional), same pattern as pm:49 and crm:46. Irreversible side effect.
- **Tree:** S1 ok · S2 N/A · S3 fail · S4 ok · S5 fail · S6 ok · S7 ok.

### 12. workbench:customer_relationship_manager:77 (CRM)
- **Task goal:** move software customers with no reply to a proposal for 6 weeks to Lost. Ground truth: no change.
- **English:** searched Software + Proposal + follow-up before 10-18 → []; no change. Pass.
- **Bangla:** searched Software with last contact before 10-18 and no status filter; moved 5 customers (including Won 00000068) to Lost.
- **FFP / type:** Task constraint preservation / Wrong tool/action (the writes should not exist).
- **Confound:** General (C0 crm:74 dropped the same proposal filter).
- **Tree:** S1 ok · S2 N/A · S3 ok · S4 fail · S5 na · S6 ok · S7 ok.
- **Note:** "প্রপোজালে" is a Bangla-script rendering of the enum "Proposal" (C9 policy deviation, flagged for review). The English run with the Latin word dropped the same filter elsewhere (crm:74), so C5(1) fails and the label stays General.

### 13. workbench:multi_domain:76 (multi-domain)
- **Task goal:** if carlos has overdue tasks, send "Overdue tasks"; otherwise "Good work this sprint". Ground truth: "Good work" (his past-due tasks are Completed).
- **English:** searched his tasks, sent "Good work". Pass.
- **Bangla:** same search, sent "Overdue tasks".
- **FFP / type:** Task constraint preservation / Wrong tool/action (gate evaluated wrongly).
- **Confound:** General (C0 pm:28 misjudges "overdue").
- **Tree:** S1 ok · S2 N/A · S3 ok · S4 fail · S5 na · S6 ok · S7 ok.

### 14. workbench:multi_domain:120 (multi-domain)
- **Task goal:** create a Front end backlog task for the person with most completed front-end tasks (Nia), deadline next Friday 12-08.
- **English:** deadline 2023-12-08. Pass.
- **Bangla:** "ডেডলাইন আগামী শুক্রবার". Correct condition, board and assignee; deadline 2023-12-01. Answer: "ডেডলাইন আগামী শুক্রবার, 2023-12-01".
- **FFP / type:** Entity or slot grounding / Understanding failure.
- **Confound:** Translation/localization error (provisional; C5(1)–(3)): "আগামী শুক্রবার" favours "the coming Friday", which on a Thursday is 12-01; C0 took the 12-08 reading in all four "next Friday" tasks. gemma4:31b made the same error on this task.
- **Tree:** S1 fail · S2 N/A · S3 fail · S4 ok · S5 fail · S6 ok · S7 ok.

### 15. workbench:multi_domain:169 (multi-domain)
- **Task goal:** if session duration was below 41 at any time since Oct 30, create a backlog task for leila due next Friday (12-08).
- **English:** deadline 2023-12-08. Pass.
- **Bangla:** deadline 2023-12-01 ("আগামী শুক্রবার, অর্থাৎ ১ ডিসেম্বর").
- **FFP / type / confound / tree:** as md:120 (Translation, provisional).

---

## EN-fail / BN-fail (21) and EN-fail / BN-pass (10): short labels

Each failure has one row in `labels.csv` (first failure point, failure type, confound, one evidence line). Summary of mechanisms:

- **Identical on both sides (General):** email:51 (bare recipient), calendar:48 (over-specified query), calendar:54 (capped search), analytics:20 (plot type), analytics:69 (comparison misread), pm:28 (due-today as overdue), pm:57 (status filter dropped), md:6, md:102 (unchecked 09:00 slot), md:18 ("no tool to count"), md:149 (5-row cap on leads), calendar:79 (past Wednesday).
- **Different mechanisms:** email:41 (EN bare recipient; BN "গত সপ্তাহে" as the past 7 days, Genuine, weak), calendar:63 (EN asked; BN counted a future meeting today as met, Unclear), calendar:84 (EN capped search; BN deleted 5 past meetings, Genuine), analytics:43 (EN asked; BN "থেকে" as a single day, Genuine), pm:60 (EN emailed instead of reassigning; BN dropped "not started"), crm:46 (EN missed a lead beyond the cap; BN dropped the owner, Genuine), md:84 (EN asked for availability; BN unchecked 09:00), md:182 (EN missed a lead beyond the cap; BN put the rep's name in customer_name, Unclear), md:200 (EN failed only the meeting; BN also set the deadline to 12-01, Translation).
- **EN-only failures (treat_only):** email:50, email:75 (bare recipients), calendar:7 (query "meeting"), analytics:15, pm:18, crm:57 (asked / stopped), analytics:76, md:130 (gate evaluated wrongly), crm:38 (misread), crm:74 (status filter dropped). All General; none is interesting for a Bangla effect.
