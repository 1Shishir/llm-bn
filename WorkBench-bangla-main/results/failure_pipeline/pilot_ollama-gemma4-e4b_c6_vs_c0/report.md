# Failure-analysis report: gemma4:e4b, English (C0) vs Bangla (C6), WorkBench 90-task pilot

Pipeline: `instructions/failure_analysis_pipeline.md`. Rules: `results/failure_pipeline/annotation_rules.md` (C1–C12 and the fix-round amendments applied). Files in this folder: `task_table.csv` (90 rows, alignment and pass/fail checked against the comparison folder), `labels.csv` (67 rows, annotator A1, validated by `failure_pipeline.py validate`), `trace_notes.md` (full §4 notes for the 15 EN-pass/BN-fail cases), `stats.json` (statistics and §10 counts, from `failure_pipeline.py stats` and `counts`).

**Status: A1 only.** The blind second review (A2) and adjudication (ADJ) that §14 requires have not been done for this model, so there is no `second_review.csv`, `adjudication.csv`, `labels_final.csv` or `agreement.json` yet. All labels are from one model annotator (`claude-opus-5-5`), not humans. Translation judgments are provisional until the native-speaker review.

Run context: gemma4:e4b on a Colab GPU through a Cloudflare tunnel, temperature 0, 2026-10-10. The C0 run was resumed after a tunnel outage (58 + 32 tasks from two sessions). Harness commit 1e5a846 with uncommitted changes (provider, Windows fixes). Details: `results/comparisons/pilot_ollama-gemma4-e4b_c6_vs_c0/report.md`.

## §1–§2. Basic outcome

| | English (C0) | Bangla (C6) |
|---|---|---|
| success | 59/90 = 65.6% (Wilson 95% CI 55.3–74.6) | 54/90 = 60.0% (49.7–69.5) |
| gap EN − BN | +5.6 pp, paired bootstrap 95% CI −5.6 to +16.7 | |
| MELR (EN − BN)/EN | 8.5%, 95% CI −8.9% to +23.6% | |

Paired outcomes: EN-pass/BN-pass 44, **EN-pass/BN-fail 15**, EN-fail/BN-pass 10, EN-fail/BN-fail 21. Exact McNemar p = 0.42. Paired odds ratio b/c = 1.5 (exact 95% CI 0.63–3.73). No Holm correction: this model is analysed alone.

| domain (n = 15) | EN | BN | EN-pass/BN-fail |
|---|---|---|---|
| email | 73% | 80% | 1 |
| calendar | 60% | 33% | 5 |
| analytics | 67% | 60% | 3 |
| project_management | 73% | 73% | 1 |
| customer_relationship_manager | 73% | 80% | 2 |
| multi_domain | 47% | 33% | 3 |

Domain numbers are descriptive only.

## §3. Cases analysed

- All 15 EN-pass/BN-fail pairs: full trace notes (`trace_notes.md`) and full labels, including the §8 decision tree.
- All 21 EN-fail/BN-fail pairs: short labels for both sides (42 rows).
- All 10 EN-fail/BN-pass pairs: short labels for the English failure (10 rows).
- EN-pass/BN-pass: not analysed.

## §10. Counts for EN-pass/BN-fail (n = 15)

| task_uid | first failure point | failure type | confound |
|---|---|---|---|
| email:21 | Premature termination | Premature abandonment | General |
| calendar:20 | Premature termination | Premature abandonment | General |
| calendar:38 | Tool-argument construction | Wrong tool argument | General |
| calendar:65 | Tool-argument construction | Wrong tool argument | General |
| calendar:88 | Tool-argument construction | Wrong tool argument | General |
| calendar:95 | Task constraint preservation | Understanding failure | **Genuine** |
| analytics:0 | Premature termination | Premature abandonment | General |
| analytics:84 | Entity or slot grounding | Understanding failure | General |
| analytics:119 | Tool-argument construction | Wrong tool argument | Unclear |
| pm:49 | Task constraint preservation | Understanding failure | **Genuine** |
| crm:66 | Task constraint preservation | Understanding failure | **Genuine** |
| crm:77 | Task constraint preservation | Wrong tool/action | General |
| md:76 | Task constraint preservation | Wrong tool/action | General |
| md:120 | Entity or slot grounding | Understanding failure | **Translation** |
| md:169 | Entity or slot grounding | Understanding failure | **Translation** |

- **Failure type:** Understanding failure 6, Wrong tool argument 4, Premature abandonment 3, Wrong tool/action 2.
- **First failure point:** Task constraint preservation 5, Tool-argument construction 4, Entity or slot grounding 3, Premature termination 3.
- **Confound:** General model weakness 9 (60%), Genuine Bangla-related 3 (20%), Translation/localization 2 (13%), Unclear 1. User-simulator 0 (none exists in WorkBench); tool/environment 0.
- **Genuine after filtering:** removing the 2 translation cases leaves 13, of which 3 (23%) are Genuine: calendar:95, pm:49, crm:66.
- **Domain:** calendar 5 (1 Genuine), analytics 3, multi_domain 3 (2 Translation), CRM 2 (1 Genuine), PM 1 (Genuine), email 1.

**Comparison sets.** Among the 21 EN-fail/BN-fail pairs, the BN side was labelled Genuine in 4 (email:41, calendar:84, analytics:43, crm:46), Translation in 1 (md:200) and Unclear in 2 (calendar:63, md:182); everything else, and every English row, is General. The 10 EN-fail/BN-pass English failures are all General.

## §11. Statistics and sensitivity

| analysis | n | EN | BN | gap (95% CI) | McNemar p |
|---|---|---|---|---|---|
| all pairs | 90 | 65.6% | 60.0% | +5.6 pp (−5.6, +16.7) | 0.42 |
| without translation-confounded pairs (md:120, md:169, md:200) | 87 | 65.5% | 62.1% | +3.4 pp (−6.9, +13.8) | 0.68 |
| without user-simulator confounds | 90 | identical to all (no user simulator) | | | |
| without tool/environment confounds | 90 | identical to all (none labelled) | | | |

The gap is not detectable in any analysis, and the intervals are wide: a drop of up to about 17 points is not ruled out.

## §12. Findings

**Finding 1: most Bangla-only failures are weaknesses the model also shows in English.** 9 of 15 EN-pass/BN-fail cases are General: asking the user instead of acting (email:21, calendar:20, analytics:0), over-specified or capped searches (calendar:38, calendar:65, calendar:88), dropped status filters and wrong gates (crm:77, md:76) and a date with no data (analytics:84). The same mechanisms produce the English failures.

**Finding 2: one repeatable Bangla-linked agent failure, the dropped owner in "Name-এর".** In pm:49, crm:66 (EN-pass/BN-fail) and crm:46 (both fail), the Bangla agent never resolves the owner written as a Latin name plus the possessive "-এর" and acts on every rep's records: 13 tasks reassigned in pm:49, 4 customers of other reps deleted in crm:66. English resolved the owner in all three. The C1 run, which shares the Bangla task text but has an English system prompt, made the same error in all three. 3 tasks is a small base, but the error is consistent across both Bangla conditions and absent in English. A second Genuine case, calendar:95 (and calendar:84 on the BN-fail side), drops "সামনে" (upcoming); C1 did not repeat it, so it is fragile.

**Finding 3: "আগামী শুক্রবার" is a translation issue.** md:120 and md:169 (and md:200) set "next Friday" to 12-01 instead of 12-08, in both Bangla conditions; English gave 12-08 every time, and gemma4:31b made the same error on md:120. This supports rewording the phrase in the owner's review (for example "পরের সপ্তাহের শুক্রবার").

**Finding 4: no detectable overall gap, but more side effects in Bangla.** Completion: 65.6% vs 60.0% (p = 0.42). Harmful side effects: 14.4% vs 22.2%. The owner and "upcoming" drops change many records at once, which is why they matter more for safety than for the completion rate.

## §13. Paper outputs (this model)

- Overall table, MELR and paired counts: §1–§2 above.
- Failure type, first failure point and confound distributions: §10.
- Confound filtering: §11.
- Case studies: pm:49 / crm:66 (owner drop), md:120 (translation), calendar:88 (capped search, general).

## §14. Quality-control checklist

- [x] Task IDs aligned between EN and BN (`failure_pipeline.py table`: alignment exact, pair classes match `paired.csv`).
- [x] Every metric has a denominator.
- [x] EN-pass/BN-fail separated from both-fail.
- [x] Translation errors not counted as Genuine (md:120, md:169, md:200 → Translation).
- [x] User-simulator errors counted separately (0; none possible).
- [x] Tool/environment failures counted separately (0).
- [ ] **A second reviewer checks a subset of labels** (A2 blind review not done).
- [ ] **Disagreements adjudicated** (pending A2).
- [x] Case studies match the counts.
- [x] Strong claims only after confound filtering (Finding 2 is stated with its n = 3 limit).

## Limitations

- A1 labels only; no blind second review or adjudication yet.
- One run per side at temperature 0; no repeats, so run-to-run noise is not measured.
- The English run spans two Colab sessions; the restarted session reported the model at 580 MB and the build was not verified.
- Uncommitted harness changes during the runs (prompts, tools and scoring unchanged).
- Translations and the Bangla system prompt are not yet reviewed by a native speaker.
- n = 90 (15 per domain); the owner-drop pattern rests on 3 tasks.
