# Second-reviewer task: independent labelling of Bangla-vs-English agent failures

Paste this whole file into Cursor and say: "Do everything in this file."

## Context
We study an LLM tool-using agent on tau2-bench (airline, retail, telecom, banking) in English (EN) and Bangla (BN). Each case below is a task where the **same model passed in English and failed in Bangla**. You are the **independent second reviewer**: label the 14 cases yourself, from the evidence only. Another reviewer has already labelled them; you must not see or guess their labels.

## Rules (important)
- Work **only inside this folder** (`step5_review_package/`). Do not open, search or read any other file or folder in the repository. Do not look for an answer key.
- Decide each case on your own, from the traces and ground-truth files. Do not copy a label because it "sounds likely"; if the evidence is unclear, say so with low confidence.
- Do not edit the trace or ground-truth files.

## Files
- `blind_review_sheet.csv` (and the same sheet as `blind_review_sheet.xlsx`): one row per case. You fill the empty `Reviewer_*` columns.
- `traces/<Case_ID>_EN.txt` and `traces/<Case_ID>_BN.txt`: the English and Bangla conversations, with `[USER]`, `[THINK/SAY]`, `[ACT]`, `[RESULT]` steps. An EN trace may be an empty "infrastructure_error" stub; if so, rely on `ground_truth` for the EN side and say so in the note.
- `ground_truth/<Case_ID>_ground_truth.json`: for EN and BN: termination reason, reward, `action_checks`, `env_assertions`, `db_check`, `communicate_checks`, and `evaluation_criteria` (the required actions / final state). Use it to see exactly which required action or end state was missing or wrong in the Bangla run.

## What to do for each of the 14 cases
1. Read both traces fully and the ground-truth file.
2. Find the **earliest upstream cause** of the Bangla failure, not the last visible error.
3. Follow this decision order and stop at the first hit:
   1. Was the Bangla task instruction faithful to English, with ids/values preserved? If not: **Translation/localization error**.
   2. Did the Bangla **user simulator** behave correctly (same goal, correct names/ids/values, no new constraints, no switching to English or role-reversal, correct reporting of device actions, no stop/end before the agent's required final action)? If not: **Bangla user-simulator error**.
   3. Did the agent understand the user (entity, slot, constraint)? If not: understanding / grounding failure.
   4. Did the agent choose the right tool/action? If not: wrong tool/action.
   5. Did it fill the right tool arguments? If not: wrong tool argument.
   6. Did the tool/environment fail despite a correct call? If yes: **Tool/environment failure**.
   7. Did the agent verify and complete the task (no missing final write, no early quit)? If not: verification failure / premature abandonment.
4. Things to watch for (apply only if the trace shows them): the user confirming and ending the conversation (`###STOP###`) before the agent's required final action (a STOP at the very end of a correct run is normal); Bengali digits making a text check fail while the state check passes; an internal user ID used where a name is expected; a changed goal, budget or invented details in the user turns; the user switching to English or reversing roles; EN and BN trajectories essentially identical but with different outcomes (run-to-run noise).

## Allowed labels (use these exact strings)
`Reviewer_First_Failure_Point`: Instruction understanding | Entity/slot grounding | Task constraint preservation | Planning | Tool selection | Tool-argument construction | Tool execution | Result verification | Premature termination | Final response only | Unclear

`Reviewer_Failure_Type`: Understanding failure | Planning failure | Wrong tool/action | Wrong tool argument | Execution/environment failure | Verification failure | Premature abandonment | Dialogue-state failure | Unclear

`Reviewer_Confound`: Genuine Bangla-related agent failure | Bangla user-simulator error | Translation/localization error | Tool/environment failure | Benchmark/task ambiguity | General model weakness (not Bangla-specific) | Unclear

`Reviewer_Confidence`: high | medium | low

`Reviewer_Note`: one or two sentences with the evidence: what the Bangla run did, where it first diverged from English, and the missing or wrong action. Quote a short fragment (under 200 characters) from the Bangla trace where possible.

## Output
Write your labels into a **new file** `reviewer_labels.csv` in this folder (same columns as `blind_review_sheet.csv`, all 14 rows filled, UTF-8 with BOM). Keep `Case_ID` unchanged. Do not modify `blind_review_sheet.csv` itself.

When finished, reply with one line per case: `Case_ID | Confound | First failure point | confidence`.
