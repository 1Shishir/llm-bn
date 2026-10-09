# Bangla vs English by capability category: analysis

Date: 2026-10-09. Data: [capability_categories.xlsx](../../analysis/cross_benchmark/capability_categories/capability_categories.xlsx) (built by `build_capability_xlsx.py`). Sheet names are given in `code`.
Success = benchmark pass (TAC: full completion). Gap = EN rate − BN rate in percentage points (pp); MELR = (EN − BN)/EN. p = exact two-sided McNemar on EN/BN pairs; "Holm" = corrected across the categories of one model. Models are never pooled.

## 1. What was done

Every task of τ²-bench (airline, retail, telecom, banking, mock; primary set plus the teammate 250), WorkBench (90 tasks) and TheAgentCompany (21 paired tasks) was assigned one primary capability category by fixed rules that do not use outcomes (rules in the `README` sheet). Pairs with an infra error on either side are dropped (162 τ² rows).

| Model | Pairs | EN | BN | Gap | MELR | p |
|---|---|---|---|---|---|---|
| gemma4:31b (τ² 447, WorkBench 90, TAC 21) | 558 | 48.2% | 40.1% | 8.1 pp | 16.7% | <0.001 |
| gpt-oss:20b (τ² 159, WorkBench 90) | 249 | 47.0% | 45.4% | 1.6 pp | 3.4% | 0.73 |

By benchmark, gemma: τ² 42.3 → 32.7% (86 EN-pass/BN-fail vs 43 EN-fail/BN-pass, p = 0.0002), WorkBench 81.1 → 82.2% (7 vs 8, p = 1.0), TAC 33.3 → 19.0% (3 vs 0, p = 0.25). gpt-oss: τ² 40.3 → 40.9% (26 vs 27), WorkBench 58.9 → 53.3% (15 vs 10, p = 0.42).

## 2. Results by category (`by_category_per_model`, `by_category_benchmark`)

**gemma4:31b**

| Category | Pairs | EN | BN | Gap pp | MELR | PF / FP | p | Holm |
|---|---|---|---|---|---|---|---|---|
| C01 Information retrieval | 9 | 88.9 | 77.8 | 11.1 | 12.5% | 1 / 0 | 1.0 | 1.0 |
| C02 Single-step state change | 107 | 75.7 | 68.2 | 7.5 | 9.9% | 17 / 9 | 0.17 | 1.0 |
| C03 Multi-step state change | 55 | 56.4 | 50.9 | 5.5 | 9.7% | 10 / 7 | 0.63 | 1.0 |
| C04 Cross-application orchestration | 15 | 53.3 | 60.0 | −6.7 | −12.5% | 2 / 3 | 1.0 | 1.0 |
| C05 Policy-constrained decision | 26 | 84.6 | 65.4 | 19.2 | 22.7% | 6 / 1 | 0.125 | 1.0 |
| C06 Guided troubleshooting | 217 | 43.3 | 33.6 | 9.7 | 22.3% | 52 / 31 | 0.028 | 0.30 |
| C07 Knowledge-base procedure | 96 | 5.2 | 3.1 | 2.1 | 40.0% | 2 / 0 | 0.50 | 1.0 |
| C08 Data analysis / quantitative | 19 | 68.4 | 52.6 | 15.8 | 23.1% | 3 / 0 | 0.25 | 1.0 |
| C09 Document / artifact production | 6 | 33.3 | 16.7 | 16.7 | 50.0% | 1 / 0 | 1.0 | 1.0 |
| C10 Multi-party NPC coordination | 6 | 50.0 | 33.3 | 16.7 | 33.3% | 1 / 0 | 1.0 | 1.0 |
| C11 Environment / system operation | 2 | 100 | 50.0 | 50.0 | 50.0% | 1 / 0 | 1.0 | 1.0 |

**gpt-oss:20b**: C01 0.0 pp (7 pairs); C02 +4.3 (92); C03 +8.1 (37); C04 0.0 (15); C05 **−8.7** (23); C06 **−10.9** (46); C07 0.0 (14); C08 **+26.7** (15, 4 vs 0, p = 0.125). Nothing is significant, and Holm gives 1.0 everywhere.

(PF = EN-pass/BN-fail, FP = EN-fail/BN-pass.)

## 3. Findings

**1. No single category carries a statistically established Bangla penalty.** With Holm across categories, every adjusted p is ≥ 0.30. The pooled gemma gap exists (p < 0.001), but it cannot be pinned to one capability. The nearest is C06 (raw p = 0.028, 217 pairs).

**2. The sign of the gap follows the benchmark and its interaction setup more than the capability.** The same capability gives opposite results in different benchmarks (gemma, `by_category_benchmark`):
- C02 single-step: WorkBench −4.2 pp (1 vs 3) against τ² +16.9 pp (16 vs 6, p = 0.052).
- C03 multi-step: WorkBench −8.3 pp against τ² +9.5 pp.

WorkBench is single-turn with no user simulator, and Bangla does not hurt there. Every category with a Bangla loss in gemma comes from a setting with a Bangla-speaking simulated counterpart (τ² user simulator, TAC NPC). This matches the failure labels below. Treat "interaction with a simulated party" as the main factor, ahead of the write count.

**3. Failure-cause labels agree (`causes_by_model_cat`, ~90 labelled EN-pass/BN-fail cases: gemma 49, gpt-oss 41; teammate-250 cases are unlabelled).**
- Bangla user-simulator error is the largest single cause: 39% of labelled cases for both models (gemma 19/49, gpt-oss 16/41). It is concentrated in C06 (gemma 6, gpt-oss 8), C05 (5 and 3), C03 (gemma 5) and C02 (3 and 4).
- General model weakness is next (gemma 17, gpt-oss 21), strongest in C02 for gpt-oss (10 of 15).
- Genuine Bangla-related agent failures are rare: gemma 8/49 (C06 3, C05 2, C03 1, C07 1, C08 1), gpt-oss 3/41 (C02, C05, C08 one each).
- Where failures start (`first_fail_by_category`): tool-argument construction dominates C02 (10 of 22 labelled); premature termination, tool selection and result verification dominate C06; planning and entity grounding dominate C05; none of these is Bangla-specific by itself.

**4. C06 guided troubleshooting is the largest category and drives gemma's τ² gap.** Gemma 43.3 → 33.6% (52 vs 31). Sub-splits (`secondary_tags`, exploratory, uncorrected):
- Persona: Hard 43.8 → 20.3% (gap 23.4 pp, p = 0.004, 64 pairs); Easy −1.4 pp (70); None 8.4 pp (83). The loss is concentrated where the simulated user is hardest, which fits a Bangla user-simulator effect better than an agent-skill effect (hypothesis, not tested).
- Number of faults: 2 faults 17.0 pp, 3 faults 17.7 pp (p = 0.029); 5+ faults sit at or near 0% EN (floor).
- Issue type: service_issue 93.1 → 75.9% (29 pairs, p = 0.062); mms_issue 12.1 → 6.1% (floor).
- gpt-oss goes the other way: 39.1 → 50.0% (−10.9 pp, 12 vs 17), so there is no shared Bangla failure mode across models in C06.

**5. Floor and ceiling effects hide gaps.** C07 banking passes only 5.2% (EN) and 3.1% (BN), so 96 pairs carry almost no information. τ² tasks with ≥ 3 expected writes pass 14.7 → 12.0% (gemma, n = 75). The gemma loss is largest for tasks with 0 or 1 expected writes (15.3 pp each, both p = 0.002) and for 11–30 EN steps (18.6 and 13.6 pp); tasks of ≤ 10 steps show no loss. This is where the models have room to fail, not necessarily where Bangla matters most.

**6. C08 data analysis (WorkBench analytics) is the only non-interactive category with the same loss in both models.** gemma 86.7 → 66.7% (3 vs 0), gpt-oss 73.3 → 46.7% (4 vs 0, p = 0.125). The labels name a chart request and tool-argument construction as first failures, with one genuine Bangla case per model. Small n; this is the best candidate for a targeted follow-up (more chart/aggregation tasks, native-speaker check of the Bangla phrasing).

**7. The TAC categories are too small to read.** C09 (6), C10 (6) and C11 (2) all show EN ≥ BN with 0 FP, but the 8 labelled TAC cases give: 1 grader/translation artifact (English keyword required while Bangla NPCs answer in Bangla), 3 run-to-run noise, 3 general weakness, 1 tool/environment failure, 0 genuine Bangla failures. C11 (sde-install-go) flips between two BN runs of the same task.

**8. C04 cross-application orchestration shows no cost** (gemma +6.7 pp for BN, gpt-oss 0.0). WorkBench multi-domain tasks look no more fragile in Bangla than single-app ones.

**9. C05 and C06 differ by model.** gemma loses in C05 (19.2 pp, 6 vs 1) and C06, but gpt-oss gains in both (−8.7 and −10.9 pp). Because the simulator, task set and Bangla prompts are identical for both models, this points to model-specific interaction behaviour rather than a uniform Bangla difficulty.

## 4. Implications for the paper

1. Report categories descriptively, as a table of gap, PF/FP and cause share per category, and say that no category survives Holm. State the pooled gemma effect separately.
2. Add the benchmark split (finding 2) as the main cross-category message: the loss appears with a simulated Bangla counterpart and not in single-turn tool use.
3. Treat the persona result (finding 4) and the C08 chart result (finding 6) as exploratory leads. Both need a pre-registered or at least corrected test before they can be claimed.
4. Merge sparse categories if a categorical test is wanted: for example interactive (C05, C06, C10) against non-interactive tool tasks (C02, C03, C04, C08), because C09–C11 have 2–6 pairs.

## 5. Limitations

- Categories are rule-based, mutually exclusive and partly benchmark-specific (C06/C07 τ² only, C09–C11 TAC only), so category and benchmark overlap heavily.
- Cause labels come from single-annotator Claude labels (τ² new 20 and TAC 8 not adjudicated), cover only labelled EN-pass/BN-fail cases, and exclude the 46 teammate-250 PF cases (no local traces).
- Sub-splits in `secondary_tags` are uncorrected exploratory tests with small cells. The persona, step-count and fault-count splits overlap.
- One trial per cell. TAC and τ² evidence shows run-to-run noise comparable to the gaps here.
- gemma τ² primary pairs are 228 in this workbook against 218 in the refresh report (unresolved dedupe/filter difference of about 10). gpt-oss has no teammate-250 run.
