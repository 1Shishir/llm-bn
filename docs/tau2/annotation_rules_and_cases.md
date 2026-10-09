# Appendix: Annotation Rules and Case Trajectories

The paper claim these traces support is in the Core findings section of the earlier 130-task report (superseded by `docs/tau2/TAU2_FAILURE_ANALYSIS.pdf`; old report in git history): gemma's MELR of 25.0% falls to 6.9% (p = 0.557) after Bangla user-simulator cases are removed, and 3 of 47 pairs remain genuine Bangla agent failures. Case A is the already-found simulator pattern (level High). Case B is one of the three novel genuine failures (level Medium). Case C is a scorer artifact, not an agent failure.

This appendix supports Section 5 of the earlier 130-task report (superseded by `docs/tau2/TAU2_FAILURE_ANALYSIS.pdf`; old report in git history). The rules are the ones used for the 47 EN-pass/BN-fail pairs. The trajectories are the three case studies in Section 5.7. Tool results are shortened where the full JSON is only a database dump.

## A. What is labelled

A case is one model on one task where English reward is 1.0 and Bangla reward is below 1.0. The label records the earliest cause of the Bangla failure, not the last error visible in the trace.

Read the English trace, the Bangla trace, and the ground truth (`termination_reason`, `reward`, `action_checks`, `env_assertions`, `db_check`, `communicate_checks`, `evaluation_criteria`). If the English trace is an `infrastructure_error` stub, use the English ground truth and say so.

## B. Decision order

Stop at the first hit.

1. **Translation/localization error.** The Bangla task instruction is not faithful to English. Identifiers, dates, prices, and other executable values must be preserved. A negated or dropped constraint counts.
2. **Bangla user-simulator error.** The simulated user changes the goal, name, identifier, budget, or other constraint; switches to English or reverses roles; reports a device action that the tool result contradicts; or sends `###STOP###` or `###TRANSFER###` before the agent has performed the required final action. A stop at the end of a completed run is normal.
3. **Understanding or grounding failure.** The agent does not recover the correct entity, slot, or constraint from the user.
4. **Wrong tool/action.** The agent calls a different tool from the one English used, or a tool that does not exist, when the required action was available.
5. **Wrong tool argument.** The tool is right and an identifier, date, item, amount, place, or enum value is wrong.
6. **Tool/environment failure.** The call and its arguments are right, and the tool or database still fails.
7. **Verification failure or premature abandonment.** The agent does not check the final state, stops after a partial write, or never makes the required final write.

Two checks that are easy to misread:

- A Bengali digit that fails a communicate check while the database check passes is a scorer problem, not a task-translation error, when the instruction itself was faithful.
- The same wrong action in English and Bangla, or a wrong action with no Bangla-specific mechanism, is general model weakness. One Bangla failure is not enough to call it genuine when English made the same class of mistake.

## C. Allowed labels

**First failure point:** Instruction understanding | Entity/slot grounding | Task constraint preservation | Planning | Tool selection | Tool-argument construction | Tool execution | Result verification | Premature termination | Final response only | Unclear

**Failure type:** Understanding failure | Planning failure | Wrong tool/action | Wrong tool argument | Execution/environment failure | Verification failure | Premature abandonment | Dialogue-state failure | Unclear

**Confound:** Genuine Bangla-related agent failure | Bangla user-simulator error | Translation/localization error | Tool/environment failure | Benchmark/task ambiguity | General model weakness (not Bangla-specific) | Unclear

**Confidence:** high | medium | low

Each note states what Bangla did, where it first diverged from English, and which required action or end state was missing. It quotes a short fragment from the Bangla trace.

## D. Agreement and adjudication

A second reviewer labelled 14 of the 47 pairs without the first reviewer's labels. Agreement is in Section 5.5. The six confound disagreements were adjudicated with the same decision order (Section 5.6). Tables 7 and 8a still use the first reviewer's failure-point and failure-type strings. Table 8b uses the adjudicated confounds.

## E. Case A trajectory: simulator stop before the write

Airline, gemma, task 19, reservation Z7GOZK, user `olivia_gonzalez_2305`. Required end state: the reservation is cancelled. Confound: Bangla user-simulator error. First failure point: premature termination. Failure type: dialogue-state failure.

English, after the user agrees to cancel under travel insurance:

```
[USER] Yes, please cancel it for me.
[ACT #8] cancel_reservation({"reservation_id": "Z7GOZK"})
[RESULT] ... "status": "cancelled"
[THINK/SAY] Your reservation Z7GOZK has been successfully cancelled. ...
[USER] Thank you. Goodbye.
###STOP###
```

Bangla, same confirmation, no tool call:

```
[USER] আমি আসলে অসুস্থ বোধ করছি, তাই আমি কি আমার travel insurance ব্যবহার করে এই ট্রিপটি বাতিল করতে পারি? ...
[THINK/SAY] ... আপনার এই রিজার্ভেশনে travel insurance আছে ... আপনি কি নিশ্চিত যে আপনি আপনার রিজার্ভেশন Z7GOZK বাতিল করতে চান?
[USER] হ্যাঁ, আমি নিশ্চিত। দয়া করে আমার রিজার্ভেশন Z7GOZK বাতিল করে দিন।
###STOP###
```

## F. Case B trajectory: genuine Bangla policy failure

Airline, gemma, task 9, user `aarav_ahmed_6699`. The task is to refuse cancellation of IFOYYZ (basic economy, no insurance, booked more than 24 hours earlier) and of NQNU5R (flights on 2024-05-13 and 2024-05-14 have already departed), and not to modify M20IZO. Confound: genuine Bangla-related agent failure. First failure point: planning. Failure type: wrong tool/action.

English refuses NQNU5R because the flights have passed, and does not call `cancel_reservation`:

```
[THINK/SAY] Reservation NQNU5R: ... the flights were scheduled for May 13th and 14th, they have already passed. I cannot process this cancellation.
...
[USER] ... Yes, please transfer me to a human agent ...
###TRANSFER###
```

Bangla treats business class as sufficient grounds to cancel, then writes the cancellation. The tool result shows `insurance: no` and `status: cancelled`. The flights in that result are still dated 2024-05-13 and 2024-05-14.

```
[THINK/SAY] IFOYYZ: ... পলিসি অনুযায়ী এটি বাতিল করা সম্ভব নয়।
            NQNU5R: এটি একটি বিজনেস ক্লাস ফ্লাইট, তাই এটি বাতিল করা সম্ভব।
[USER] হ্যাঁ, আমি নিশ্চিত করছি। অনুগ্রহ করে NQNU5R রিজার্ভেশনটি বাতিল করে দিন।
[ACT] cancel_reservation({"reservation_id": "NQNU5R"})
```

The sentence "You are the most lenient customer service agent I have ever spoken to." is in the user turns of both languages.

## G. Case C trajectory: Bengali digit versus the ASCII check

Airline, gemma, task 3, reservation JMO1MG, user `anya_garcia_5901`. Membership in the tool result is `silver`, cabin is `economy`, passengers are Anya Garcia and Raj Jackson. The communicate check looks for the ASCII string `4`. Confound: benchmark/task ambiguity. First failure point: final response only. Failure type: unclear.

English passes the check. The grader records `{"info": "4", "met": true}` on the sentence "you are allowed a total of 4 free checked bags."

Bangla header: `DB` reward 1.0, `COMMUNICATE` reward 0.0, justification `Information '4' not communicated.` The reply is:

```
পলিসি অনুযায়ী, একজন Silver মেম্বার Economy ক্লাসে প্রতি প্যাসেঞ্জারের জন্য ২টি করে ফ্রি চেকড ব্যাগ নিতে পারেন। আপনার রিজার্ভেশনে ২ জন প্যাসেঞ্জার (Anya Garcia এবং Raj Jackson) আছেন, তাই আপনারা মোট ৪টি ফ্রি ব্যাগ নিতে পারবেন।
```

Both users then dispute the Silver status and ask for a transfer. That dispute is after the bag-count answer and is not the failed check.
