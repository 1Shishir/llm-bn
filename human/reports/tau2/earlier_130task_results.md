# Final Analysis Report: English-to-Bangla Tool-Agent Failures

## Setup

We evaluate τ²-bench tasks from airline, retail, telecom, and banking in paired English (EN) and Bangla (BN) conditions. The analysis uses the 130 tasks that are gradeable in all four conditions: gemma4-31b EN/BN and gpt-oss EN/BN (520 runs, one trial each). Success means reward >= 1.0. Runs ending in infrastructure error are excluded. MELR is `(EN - BN) / EN`.

Data sources: `analysis/step1_basic_metrics_130.xlsx`, `analysis/step2_inference_130.xlsx`, `analysis/step3_cases_ENpass_BNfail.xlsx`, `analysis/step4_all_trace_notes.xlsx`, the second-review package in `analysis/step5_review_package/`, and a re-mining of all 520 raw `results.json` runs (Section "Run-level log mining"). Numbers in Tables 1-3 were re-verified against the raw logs.

## Core Finding

The raw Bangla degradation is **model-dependent**: gemma4-31b drops from 55.4% to 41.5% (gap 13.8 points, MELR 25.0%, McNemar p = 0.006); gpt-oss shows no drop (36.9% EN vs 38.5% BN).

The failures that do appear are **type-consistent across both models**: Bangla agents fail mainly at (1) entity grounding during authentication, (2) argument fidelity on write tools, and (3) doing less lookup, not at tool syntax. On top of this, the user simulator and the localized scenarios add artifacts that inflate the gap but do not fully explain it.

**Paper claim:** Bangla localization of a tool-agent benchmark (a) exposes a small set of reproducible agent failure types, mostly entity/name grounding and argument fidelity, and (b) introduces evaluation artifacts (user-simulator behavior, untranslated IDs) that account for a large but not complete share of the measured gap. Gap size depends on the model; failure types do not.

## Key Results

**Table 1. Paired success rates on the 130-task set.**

| Model | n | EN | BN | Gap (pts) | MELR [95% CI] | EN-pass/BN-pass | EN-pass/BN-fail | EN-fail/BN-pass | EN-fail/BN-fail | McNemar p |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gemma4-31b | 130 | 55.4 | 41.5 | 13.8 | 25.0% [9.1, 39.4] | 43 | 29 | 11 | 47 | 0.006 |
| gpt-oss | 130 | 36.9 | 38.5 | -1.5 | -4.2% [-34.3, 19.6] | 30 | 18 | 20 | 62 | 0.871 |

**Table 2. Results by domain.**

| Domain | Model | n | EN | BN | MELR | EN-pass/BN-fail | EN-fail/BN-pass | p |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Airline | gemma4-31b | 48 | 64.6 | 43.8 | 32.3% | 12 | 2 | 0.013 |
| Airline | gpt-oss | 48 | 39.6 | 45.8 | -15.8% | 3 | 6 | 0.508 |
| Retail | gemma4-31b | 41 | 73.2 | 51.2 | 30.0% | 11 | 2 | 0.022 |
| Retail | gpt-oss | 41 | 43.9 | 26.8 | 38.9% | 10 | 3 | 0.092 |
| Telecom | gemma4-31b | 27 | 29.6 | 37.0 | -25.0% | 5 | 7 | 0.774 |
| Telecom | gpt-oss | 27 | 29.6 | 51.9 | -75.0% | 5 | 11 | 0.210 |
| Banking | gemma4-31b | 14 | 21.4 | 14.3 | 33.3% | 1 | 0 | 1.000 |
| Banking | gpt-oss | 14 | 21.4 | 21.4 | 0.0% | 0 | 0 | 1.000 |

**Statistical robustness.** gemma's overall drop survives Holm correction (p = 0.013) and replicates on the full 435-task gemma set (MELR 24.2%, p < 0.001). The gap is larger for gemma than for gpt-oss by 15.4 points in paired bootstrap analysis (95% CI [2.3, 27.7], p = 0.021). Per-domain effects are large for airline and retail but do not survive Holm correction.

## Failure Types Shared by Both Models (main new finding)

Pooled over gemma and gpt-oss, mined from all 520 runs (not only the flipped pairs):

**Table 3. Failure types that increase in Bangla (both models).**

| Failure type | EN | BN | gemma EN→BN | gpt-oss EN→BN |
|---|---:|---:|---:|---:|
| Authentication "user not found" (runs, among runs that call the lookup) | 4 / 68 | 18 / 65 | 0 / 34 → 9 / 33 | 4 / 34 → 9 / 32 |
| Recovered after a failed lookup | 1 / 4 | 4 / 18 | – → 4 / 9 | 1 / 4 → 0 / 9 |
| Right write tool, wrong arguments (action mismatches) | 72 | 103 | 18 → 38 | 54 → 65 |
| Fewer lookup (read) calls per run | – | −0.7 | −0.75 (p = 0.003) | −0.66 (n.s.) |
| Premature `###STOP###` before the required write (runs) | 30 | 41 | 13 → 21 | 17 → 20 |

**1. Entity grounding in authentication.** Bangla runs fail the name/ZIP lookup about five times as often (18/65 vs 4/68), and 14 of those 18 runs end in task failure. The mechanism differs by model, but the type is the same:
- gemma passes the raw user ID as the name (`first_name="mei", last_name="kovacs_8020"`): 5 Bangla tasks, 0 English.
- gpt-oss passes Bengali-script names (`"সোফিয়া"`) to a database that stores Latin names: 5 calls, all fail.
- Neither model reliably recovers by falling back to the email, `get_user_details`, or transliterating back to Latin (4 of 18 recovered).

**2. Argument fidelity on write tools.** In Bangla the agents call the correct write tool with wrong arguments more often (103 vs 72 expected-action mismatches). Examples: invented "2 free bags" when the user asked for none (airline task 8), invented order IDs such as `ORD-8273645` (retail), wrong flight combinations (airline). The effect is larger for gemma (18→38) than gpt-oss (54→65), so claim "more frequent", not "doubled", and not yet separated from simulator-caused cases.

**3. Less lookup, same writes.** Per run, Bangla agents make fewer read/lookup calls (gemma 5.45→4.70, gpt-oss 4.78→4.12) but the same number of write calls (gemma 1.65 vs 1.61; gpt-oss 2.12 vs 2.18). The agent acts about as much but verifies less. This fits the failure types above (acting on unverified IDs and arguments) and is a better-supported behavioral claim than any claim about "thinking less".

**4. Failures are action-level, not wording-level.** About 95% of failed runs fail the database/action checks; communicate-check failures are rare (EN 9 vs BN 12 runs in total). Bangla agents do the wrong thing, not say the wrong thing.

## Evaluation Artifacts

**Table 4. Confound classification of the 47 English-pass/Bangla-fail pairs after manual adjudication.**

| Confound | gemma | gpt-oss | Total | Airline | Retail | Telecom | Banking |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bangla user-simulator error | 14 | 11 | 25 (53%) | 2 | 19 | 4 | 0 |
| General model weakness, not Bangla-specific | 12 | 5 | 17 (36%) | 9 | 1 | 6 | 1 |
| Genuine Bangla-related agent failure | 1 | 2 | 3 (6%) | 2 | 1 | 0 | 0 |
| Translation/localization error | 1 | 0 | 1 (2%) | 1 | 0 | 0 | 0 |
| Benchmark/task ambiguity | 1 | 0 | 1 (2%) | 1 | 0 | 0 | 0 |
| Tool/environment failure | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **29** | **18** | **47** | **15** | **21** | **10** | **1** |

Recurring simulator patterns: `###STOP###` emitted together with the confirmation (before the write), internal IDs surfaced as names, role reversal or switching to English, invented order IDs, changed task constraints.

**Important caveats found on re-verification:**
- **The manual filter is one-sided.** It removes only EN-pass/BN-fail artifacts, so it biases results toward BN ≥ EN (it turns gpt-oss into "BN significantly better", p = 0.019). Do not use it as the headline.
- **Premature STOP is not Bangla-only.** It also occurs in English (gemma 13 runs EN vs 21 BN; gpt-oss 17 vs 20). The English baseline is contaminated too; Bangla adds a handful of cases, not 25.
- **Clustering.** Five of the retail "simulator errors" are the same user (`mei_kovacs_8020`), and the ID-as-name problem originates in the translated scenario (`known_info` keeps the raw ID). Tasks are not fully independent.
- **Label reliability.** Second-review agreement: exact confound labels 57% (kappa = 0.39); artifact-vs-agent split 12/14 (kappa = 0.71). Use the coarse split, and fine labels only as diagnosis.

**Table 5. Symmetric filtering (automatic detector: premature STOP in either language removes the task).**

| Setting | Model | n | EN | BN | EN-pass/BN-fail | EN-fail/BN-pass | p |
|---|---|---:|---:|---:|---:|---:|---:|
| All cases | gemma | 130 | 55.4 | 41.5 | 29 | 11 | 0.006 |
| Premature STOP removed (both languages) | gemma | 104 | 60.6 | 50.0 | 20 | 9 | 0.061 |
| Manual simulator filter (one-sided, for reference) | gemma | 116 | 50.0 | 46.6 | 15 | 11 | 0.557 |
| All cases | gpt-oss | 130 | 36.9 | 38.5 | 18 | 20 | 0.871 |
| Premature STOP removed (both languages) | gpt-oss | 101 | 42.6 | 47.5 | 13 | 18 | 0.473 |

Reading: artifacts explain part of gemma's gap, but about 10 points remain after the symmetric filter (marginal, p = 0.061). State it as "artifacts account for a substantial part", not "the gap disappears".

## Other Interesting Findings (not language-specific)

These are observations from the logs that are worth reporting but are not claims about Bangla impairment.

1. **The user simulator drifts under Bangla but this does not hurt success.** In gpt-oss runs the simulated user answers mostly in English in 69 of 130 Bangla runs (gemma: 13). Success is not lower in those runs (gpt-oss 38% vs 28-59% in other buckets), so language drift by itself is not the cause of failures. Role reversal (the "user" instructing the agent) is the harmful variant.
2. **Agent language compliance.** gemma answers in Bangla in essentially all BN runs (97%); gpt-oss falls back to English in 22 of 130 (17%). Falling back to English did not reduce success (12 of 22 passed).
3. **The two models mostly fail on different tasks.** Both pass in only 38 tasks (EN) and 27 (BN); they disagree in 44 (EN) and 50 (BN). Only 13 tasks are EN-pass/BN-fail for both models (7 retail, 5 telecom, 1 airline), a core set that is more likely to be genuinely Bangla-sensitive. A model-by-model comparison alone is therefore unstable with one trial.
4. **Domain direction is not uniform.** Telecom is better in Bangla for both models (gemma 29.6→37.0, gpt-oss 29.6→51.9), with shorter conversations. In telecom the user must act on a simulated device, so this likely reflects simulator behavior, not Bangla helping. Treat as hypothesis.
5. **Bangla turns are shorter in words.** gpt-oss user turns 52→37 words, agent turns 65→55; gemma essentially unchanged. Word counts are not token counts, so this is surface description only.
6. **Reasoning-token claim withdrawn.** On all gemma pairs, completion tokens are about equal across languages (median BN/EN ratio 1.12; 1.02 on flipped pairs). The gpt-oss token logs are unreliable (EN stubs). The earlier "uses more tokens but still fails" statement rested on 4 cases and should not be used.
7. **Error-recovery gap.** Beyond authentication, failed tool calls are followed by retries of near-identical calls: duplicate calls are common (gemma EN 42, BN 19; gpt-oss EN 44, BN 61).

## Failure Case Table (non-simulator candidates)

| Case | Model | Root cause | Same issue in English? | Interpretation |
|---|---|---|---|---|
| R06 | gemma | Policy hierarchy failure: cancelled NQNU5R because it was business class, ignoring that the flights had already departed. | No. English refused the cancellation. | Reasoning-quality issue. |
| R09 | gpt-oss | Product-constraint ranking failure: selected an 80% keyboard instead of the required full-size no-backlight fallback. | No. English selected the correct item. | Constraint-selection failure. |
| R12 | gemma | Translation error: the Bangla instruction negated the 8am-9pm window. | No. | Not an agent-reasoning example. |
| R14 | gpt-oss | Task-frame failure: treated a new booking as modifying an existing reservation, then transferred. | English trace is an infrastructure stub. | Weaker evidence. |

Claimable wording: Bangla appears to make constraint selection and entity grounding less reliable. Avoid saying Bangla makes the model "think less" or that an architecture is the cause.

## Figures to Include

1. **Figure 1.** Task success by language (`figures/success-by-language.svg`).
2. **Figure 2.** MELR by domain and model (`figures/melr-by-domain.svg`).
3. **Figure 3.** Confound counts for the 47 pairs (`figures/confound-counts.svg`).
4. **Figure 4.** MELR before and after filtering (`figures/melr-before-after.svg`). Needs regenerating with the symmetric filter (Table 5), not the one-sided one.
5. **Figure 5 (new, to create).** Authentication failure rate and write-argument mismatches, EN vs BN, per model (Table 3).

## Case Studies

**Case A: Bangla simulator stops before the required write.** Airline gemma task 19. The user confirms cancellation of Z7GOZK, but the simulator emits `###STOP###` before the agent can call `cancel_reservation`. English calls the tool first. Simulator artifact (note: a similar pattern also occurs in English at a lower rate).

**Case B: Genuine Bangla policy failure.** Airline gemma task 9. English refuses to cancel NQNU5R because the flights have departed. Bangla notices the reservation is business class and cancels it anyway.

**Case C: Correct Bangla answer fails an English string check.** Airline gemma task 3. Bangla says `৪টি` free bags; the database check passes, but the communicate check expects ASCII `4`. Benchmark ambiguity.

**Case D (new): Identity string used as a name.** Retail task 6, gemma BN. The user says its name is `mei_kovacs_8020`; the agent calls `find_user_id_by_name_zip(first_name="mei", last_name="kovacs_8020")`, gets "User not found", and never tries the ID with `get_user_details` or splits it into a name. English, same scenario, succeeds because the user says "Mei Kovacs".

**Case E (new): Bengali-script name sent to the database.** Retail task 53, gpt-oss BN. The agent sends `first_name="সোহাই"` (a corrupted Bengali transliteration of "Sofia"), authentication fails twice, and the run fails.

Longer trajectories and annotation rules are in `human/methodology/appendix_annotation_and_trajectories.md`.

## Final Paper Claims

1. gemma4-31b shows a statistically significant raw Bangla degradation; gpt-oss does not. Gap size is model-dependent.
2. Bangla agents share failure types across models: entity/name grounding in authentication (about 5x more lookup failures, poor recovery) and wrong arguments on write tools, together with fewer lookup calls.
3. Failures are action-level, not tool syntax or response wording.
4. Evaluation artifacts (user-simulator STOP/role reversal, untranslated IDs, string checks) account for a substantial part of gemma's gap, but not all of it (about 10 points remain after symmetric filtering, p = 0.061). The artifact filter must be applied to both directions.
5. Models mostly fail on different tasks (disagreement on about a third of tasks); only 13 tasks fail in Bangla for both, so claims should be stated per failure type, not per model.
6. The experiment measures behavior, not internal reasoning or architecture.

## Limitations

- The 130-task set is dominated by airline and retail; telecom and banking are small.
- Per-domain effects do not survive Holm correction.
- One trial per task; run-to-run noise is not estimated. Tasks are clustered (e.g. one retail user in several tasks), so McNemar p-values are optimistic.
- The gpt-oss comparison is limited to tasks where all four conditions were gradeable.
- The manual simulator filter is one-directional; the automatic symmetric detector only covers premature STOP, not other simulator patterns.
- The wrong-argument and fewer-lookup counts have not been separated from simulator-caused cases and need verification before they are headline claims.
- Fine-grained failure labels have modest second-review agreement.
- gpt-oss token logs are unreliable; no claim about reasoning effort.
- We do not claim architecture-level causality.

## Next Steps Before Submission

- Re-run with multiple trials, or at least a second trial for the 13 both-model failures.
- Fix the scenario translation so IDs are not given as names, and re-run the affected retail tasks.
- Label EN-fail/BN-pass cases for artifacts too (symmetric adjudication).
- Regenerate Figure 4 and create Figure 5.
