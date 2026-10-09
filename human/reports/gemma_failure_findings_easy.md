Bangla Failure Findings for Gemma 4 on tau2-bench

Simple summary

The Bangla runs did not mainly fail because tool calls were broken. The main problem was dialogue-state fidelity. In Bangla, the user-simulator sometimes ended too early, changed the task meaning, or gave wrong slot values. Because of that, the agent either did not get a chance to call the final tool, or it wrote the wrong final database state.

One-line finding

Bangla reduced reliability because Gemma, especially as the user simulator, sometimes confused confirmation with completion, corrupted identity slots, or changed constraints, causing missing or wrong final database actions.

What STOP means

###STOP### is a special benchmark token. The simulated user writes it when the task is finished. When the system sees ###STOP###, the conversation ends.

This is normal in both English and Bangla. The problem is timing. In English, ###STOP### usually comes after the agent finishes the tool action. In some Bangla runs, ###STOP### came right after the user said yes, before the agent could call the final tool.

Main failure causes

1. Premature STOP before final tool call

Real case: retail task 0.

In the Bangla trace, the agent asked the user to confirm an exchange. The user replied yes and immediately added ###STOP###. The trace ended. The agent never called exchange_delivered_order_items. Therefore the database was not updated and the task failed.

In the English trace, the user said yes, then the agent called exchange_delivered_order_items, then the user added ###STOP###. That run passed.

Easy explanation: Bangla stopped after agreement, but before execution.

Paper wording: Some Bangla failures came from premature user termination: the Bangla user simulator emitted the ###STOP### end token immediately after confirming an action, ending the dialogue before the agent could execute the required final tool call.

2. User gave internal id as name

Real case: retail task 5.

In the Bangla trace, the user said: my name is mei_kovacs_8020 and zip code is 28236. The agent used that as the name and called find_user_id_by_name_zip with first_name = mei_kovacs_8020. The tool returned User not found.

In the English trace, the user said: my name is Mei Kovacs and my zip code is 28236. The lookup succeeded and returned mei_kovacs_8020.

Easy explanation: The Bangla user simulator gave the account id instead of the real name.

Paper wording: Some Bangla failures were caused by entity-slot corruption in the user simulator: internal identifiers were surfaced as natural-language names, causing authentication tools to fail.

3. Bangla changed the task constraint

Real case: airline incremental task 34.

In English, the user learned the total cost was 222 dollars. The user had a 200 dollar budget and refused to continue. So the agent correctly did not change the reservation.

In Bangla, the dialogue moved to a lower-cost path, 102 dollars, and the user accepted payment by gift card. The agent updated the reservation. This created a final database state different from the benchmark target.

Easy explanation: The Bangla conversation did not preserve the same decision path as the English task.

Paper wording: In some cases, the Bangla user simulator changed decision constraints, such as budget acceptance, producing a valid-looking conversation but a database state inconsistent with the benchmark target.

4. Compound task only partly finished

Real case: retail incremental task 42.

The task had two parts. First, update address. Second, modify a jigsaw puzzle order. In Bangla, the address update succeeded. Then the agent found the correct jigsaw replacement and asked for confirmation. The user confirmed and immediately added ###STOP###. The agent never called modify_pending_order_items.

In English, after the user confirmed, the agent called modify_pending_order_items and the task passed.

Easy explanation: Bangla completed the first part, but stopped before the second final write action.

Paper wording: Bangla failures often appeared in compound tasks: the model completed earlier subtasks but terminated after confirming a later subtask, leaving the final required write action unexecuted.

What this means

These failures should not be described as simple translation errors. The translated Bangla task text may be correct. The issue is that Gemma, acting as the Bangla user simulator, follows the benchmark conversation protocol less reliably.

Important distinction

Not a strong finding: Bangla breaks JSON or tool syntax.

Stronger finding: Bangla weakens protocol following and state tracking in multi-turn agent-user interaction.

Suggested final paper sentence

Our log analysis shows that Gemma 4's Bangla failures were driven less by malformed tool calls and more by dialogue-state errors: the Bangla user simulator sometimes terminated early, corrupted entity slots, or changed task constraints, which led to missing or incorrect final database updates.

Evidence files checked

- tau2-bench-bn/data/simulations/bn100_retail/traces/trace_0_t0.txt
- tau2-bench-bn/data/simulations/en100_retail/traces/trace_0_t0.txt
- tau2-bench-bn/data/simulations/bn100_retail/traces/trace_5_t0.txt
- tau2-bench-bn/data/simulations/en100_retail/traces/trace_5_t0.txt
- tau2-bench-bn/data/simulations/bn_inc_airline/traces/trace_34_t0.txt
- tau2-bench-bn/data/simulations/en_inc_airline/traces/trace_34_t0.txt
- tau2-bench-bn/data/simulations/bn_inc_retail/traces/trace_42_t0.txt
- tau2-bench-bn/data/simulations/en_inc_retail/traces/trace_42_t0.txt
