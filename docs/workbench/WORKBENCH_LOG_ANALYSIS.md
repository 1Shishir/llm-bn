# WorkBench: pipeline recap + log analysis (EN C0 vs BN C6)

_2026-10-08. Inputs are read-only: `WorkBench-bangla-main/results/{comparisons,failure_pipeline,logs}`. Scripts and raw output are in this folder (`log_analysis.py`, `err.py`, `traj.py`, `dup.py`, `log_analysis_output.txt`). The raw `*_traces.json` files are not in this copy, so trajectory numbers come from `task_table.csv` (parsed call lists), `per_task_*.csv` (requests, tool calls, errors) and the console logs._

## 1. Pipeline results (already produced; unchanged)

| model | EN (C0) | BN (C6) | gap | McNemar p | EN-pass/BN-fail : EN-fail/BN-pass |
|---|---|---|---|---|---|
| gemma4:31b | 73/90 = 81.1% | 74/90 = 82.2% | −1.1 pp | 1.00 | 7 : 8 |
| gpt-oss:20b | 53/90 = 58.9% | 48/90 = 53.3% | +5.6 pp | 0.42 | 15 : 10 |

Failure pipeline: gemma 3/7 EN-pass/BN-fail are general weaknesses, 2 genuine Bangla (time phrases, chart type), 1 translation, 1 ambiguity. gpt-oss is 14/15 general and 11/15 tool-argument construction. I did not redo any labelling.

## 2. What the logs add

### F1. Gemma's Bangla runs are leaner, and English looping explains much of it (new, paper-worthy)
- Per task, BN used fewer LLM requests (3.29 vs 3.78; Wilcoxon p = 0.007) and fewer tool calls (3.17 vs 3.96; BN/EN = 0.80, p = 0.013) with no loss in accuracy.
- The reduction is largest in analytics (0.53) and CRM (0.74), and is near 1.0 in email, calendar and project management.
- **Duplicate read-only calls** (exact same call string repeated within a task): EN 40, BN 0. Of the 40, 34 come from two analytics tasks where English looped to the iteration limit (analytics:76 = 18 repeats; analytics:98 = 16 repeats). The other 6 are in 2 passing tasks.
- analytics:98 is the case where English "passed" only after looping. It is also the weakest label in the pipeline (Benchmark ambiguity). The logs support the pipeline's caveat that this EN pass is fragile.
- Iteration-limit stops: EN 1, C1 2, BN 0 (gemma).
- gpt-oss shows the same direction but weaker and not significant (tool calls BN/EN 0.89, p = 0.36; duplicates 12 vs 8).
- Cross-benchmark link: "fewer lookups" was listed as a shared τ² failure type. In WorkBench fewer lookups are accompanied by no accuracy loss. The paper should say that fewer lookups is not a failure by itself; what matters is whether the missing lookup was needed.
- Caveat: one run per side. The p-values are exploratory and uncorrected; after Holm over the 13 tests I ran, the request and tool-call differences are not significant (see Limits). Treat F1 as descriptive, anchored on the duplicate-read counts.

### F2. Latency / cost tax of Bangla output (new, needs a controlled rerun)
Gemma wall time per LLM request, from the logs (single worker, same 90 tasks):

| condition | requests | total time | s/request |
|---|---|---|---|
| C0 (EN) | 340 | 335 s | 0.99 |
| C1 (BN task, free reply) | 342 | 361 s | 1.06 |
| C6 (BN, reply forced to Bangla) | 296 | 376 s | 1.27 |

- C6 made 13% fewer requests but took 12% more total time, so each request was about 29% slower. Per-task time is 3.7 s (EN) vs 4.2 s (BN), Mann-Whitney p = 0.002.
- Likely cause: Bangla output costs more tokens, but the logs record no token counts, so this is not shown.
- Confounds: C0 ran on 2026-10-04 and C6 on 2026-10-05 against a shared cloud provider.
- For the paper: report it as a motivating observation only. To make it a claim, rerun interleaved and log usage tokens.

### F3. Provider failures do not drive the gpt-oss gap (robustness check for the paper)
- gpt-oss logs show unstable infrastructure: 35 timeouts and 9 HTTP 500s in the C0 resume pass, and 12 + 34 HTTP 500s plus 11 timeouts and 3 connection errors across the two C6 passes. Both gpt-oss conditions needed several resumes spread over 2 days.
- Final crash rows in the scored runs (all are scored as failures):

| cause | EN | BN |
|---|---|---|
| provider 500 / timeout | 3 | 3 |
| garbled argument name (`new?`, `newvalue`, `field`, `value_to_plot`, ...) | 2 | 5 |
| iteration limit | 1 | 0 |
| gemma (all causes) | 1 | 0 |

- **Sensitivity (drop every pair with a provider error on either side):**

| analysis | n pairs | EN | BN | EN-pass/BN-fail : EN-fail/BN-pass | McNemar p |
|---|---|---|---|---|---|
| all | 90 | 58.9% | 53.3% | 15 : 10 | 0.42 |
| provider-error pairs dropped | 85 | 62.4% | 55.3% | 15 : 9 | 0.31 |

  The conclusion is unchanged. The gap grows from 5.6 pp to 7.1 pp and stays non-significant.
- All 14 crash rows are failures. The harness does not retry a model that sends a bad argument name, so these count against the model, correctly.
- Garbled argument names are 5 BN vs 2 EN (Fisher p about 0.44, not significant). Two of the three EN-pass/BN-fail pairs with such a crash (analytics:43, CRM:53) are in gpt-oss's EN-pass/BN-fail set. This is a hypothesis for tool-call formatting robustness in Bangla context on the weaker model, not a finding.

### F4. Harness bug: the console "Accuracy" line is wrong for resumed runs (reproducibility note)
- Logs of resumed runs end with `Accuracy: 8.89% (8 out of 90)` (gpt-oss C0) and `6.67% (6 out of 90)` (gpt-oss C6). The reported rates are 58.9% and 53.3%.
- Cause: on resume the harness carries prior `function_calls` as strings, not lists, and the in-process scorer iterates them character by character. The log then fills with about 30,000 `Action failed: .` style warnings.
- The reported numbers are not affected: `compare_conditions.py` re-scores from the saved CSV with `ast.literal_eval` (`metrics.py:293`). The non-resumed gemma logs agree exactly (81.11%, 82.22%, 82.22%).
- Action: do not quote accuracy from gpt-oss console logs. Add one sentence to the appendix, and fix the bug before the next resumed run.

### F5. Confirmations (no new claim, can be cited)
- Gemma: no HTTP error, no timeout, no non-200 response in any of the 3 clean runs (340, 342 and 296 requests); the only run-level failures are the iteration-limit stops above.
- Gemma C1 (Bangla task, English system prompt and tools) = C6 = 82.2%. For gemma, adding a Bangla system prompt and forced Bangla output changes accuracy by 0 pp, consistent with "interface language does not matter" on WorkBench.
- Earlier pipeline check, re-stated: no Bangla-script character in any tool-call argument (285 BN and 356 EN calls).

## 3. What to put in the paper

| priority | item | where |
|---|---|---|
| **Add** | F1: Bangla runs are leaner; English loops (34/40 duplicate reads from two tasks) account for part of the call gap | WorkBench results / analysis; supports why "fewer lookups" is not automatically a failure |
| **Add (hedged)** | F2: about 29% higher per-request latency under forced-Bangla output, as a cost observation, flagged as confounded (different days) | discussion or limitations |
| **Add** | F3 sensitivity row (drop provider-error pairs) | appendix robustness table |
| **Add** | F4 one-sentence harness note; keep the scoring source (CSV re-score) explicit | appendix / reproducibility |
| Hold | garbled argument names 5 vs 2 | only if repeat runs reproduce it |
| Skip | gpt-oss wall-clock time | dominated by provider queueing, not model behaviour |

## 4. Limits
One run per cell; different days for EN and BN; gpt-oss runs were resumed over 2 days; efficiency tests are exploratory (13 tests run, uncorrected p-values quoted; under Holm over all 13 only the per-task time difference, p = 0.002 → 0.026, survives, and the request/tool-call reductions, p = 0.007 and 0.013 → 0.084 and 0.143, do not, so F1 is a descriptive observation backed by the duplicate-read counts, not a tested effect); labels in the pipeline are model-annotated; no token counts logged.
