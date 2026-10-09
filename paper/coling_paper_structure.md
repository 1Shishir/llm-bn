# COLING 2027 Paper Structure Guide

Proposed title: **BanglaAgentEval: Diagnosing English-to-Bangla Failures in Tool-Using Language Agents**

This is the **page-safe version**. It is designed to fit a COLING-style long paper if details are moved to the appendix. The main paper should be an analysis-centered benchmark paper: the benchmark is important, but the main contribution is the controlled evidence that Bangla exposes tool-agent failures hidden by English-only evaluation.

Target main-body budget: **8-10 pages**.

## Page Budget

- Abstract: 0.25 page
- 1. Introduction: 1 page
- 2. Related Work: 0.75 page
- 3. Bangla Agent Evaluation Suite: 1.25 pages
- 4. Experimental Design: 1.25 pages
- 5. Results and Diagnostic Analysis: 2.5-3 pages
- 6. Discussion: 0.75 page
- 7. Conclusion: 0.25 page
- Limitations: 0.5 page
- Ethical Considerations: 0.25 page

Move long prompts, full benchmark details, full translation examples, annotation guidelines, complete statistical tables, and long trajectories to appendices.

## Global Rules

1. Do not present the work as only a translated benchmark.
2. Define **MELR** once and use it consistently as the main English-to-Bangla degradation metric.
3. Use paired comparison: same task, same model, same environment, English vs Bangla.
4. Treat **EN-pass/BN-fail** cases as the clearest signal of Bangla-specific degradation.
5. Separate genuine Bangla failures from translation, user-simulator, tool, environment, and benchmark ambiguity confounds.
6. Report denominators, confidence intervals, effect sizes, and corrected paired tests.
7. Keep claims modest and evidence-based.

## Abstract

Must include:

- Problem: English-only tool-agent evaluation may overestimate reliability for Bangla users.
- Gap: multilingual benchmarks rarely test full interactive tool use.
- Method: controlled English-Bangla paired evaluation over localized agent benchmarks.
- Scope: number of benchmarks, tasks, models, and runs.
- Metrics: task success, MELR, paired significance tests, and failure analysis.
- Main finding: the strongest quantitative gap and strongest repeated failure pattern.
- Caution: mention confound filtering so the result is not framed as translation noise.

## 1. Introduction

Must include:

- Why tool-using agents need multilingual evaluation beyond normal LLM text tasks.
- Why Bangla is important and under-tested.
- Main research question: when the same task is run in English and Bangla, what breaks?
- One short paragraph explaining the paired design.
- Contributions in 3-4 bullets:
  - Bangla localized agent evaluation suite.
  - Controlled English-Bangla paired experiments.
  - MELR-based performance degradation analysis.
  - Diagnostic failure taxonomy with confound filtering.
- Short preview of findings, without causal overclaiming.

## 2. Related Work

Keep this short. Use three compact paragraphs, not many subsections.

Must cover:

- Multilingual and low-resource benchmarks such as MEGA, SeaEval, P-MMEval, IberoBench, and AraDiCE.
- Agent/tool-use and user-simulator benchmarks.
- Translation/localization and diagnostic failure-analysis work.

Must state the difference clearly: this paper studies **interactive Bangla tool-use failures with paired English-Bangla trajectory analysis**.

## 3. Bangla Agent Evaluation Suite

Purpose: describe what was built and prove it is valid enough for evaluation.

### 3.1 Source Benchmarks and Evaluation Conditions

Must include:

- Source benchmarks, domains, task counts, and task types.
- English baseline condition and Bangla condition.
- What stays constant across English and Bangla.
- Task inclusion/exclusion criteria.

### 3.2 Translation, Localization, and Validation

Must include:

- What was translated and what was preserved.
- Protected tokens: tool names, IDs, enum values, database keys, canonical values.
- Mapping from Bangla localized values to executable canonical forms.
- Human validation: adequacy, fluency, terminology, executable-token preservation, user-simulator correctness, and answerability.

Put full translation rules, examples, and validation sheets in the appendix.

## 4. Experimental Design

Purpose: make the experiment reproducible and statistically credible.

### 4.1 Models, Agents, and Runs

Must include:

- Models, versions, providers, and dates.
- Agent framework, prompts, decoding settings, max steps, retry rules, and tool-call settings.
- Benchmarks, task counts, run counts, and repeated-run policy.

### 4.2 Metrics, Tests, and Controls

Must include:

- Main outcome: task success or final-state success.
- Main degradation metric: **MELR**, the English-to-Bangla relative loss in task success over the same paired task population.
- Absolute English-Bangla success gap.
- Completion/coverage rate.
- EN-pass/BN-fail, EN-fail/BN-pass, both-pass, both-fail counts.
- McNemar test for paired pass/fail outcomes.
- Holm correction for multiple comparisons.
- Confidence intervals and effect sizes.
- Controls for translation, user-simulator, tool, and environment failures.

### 4.3 Trajectory Logging and Annotation

Must include:

- Log task ID, language, user message, model outputs, tool calls, tool arguments, tool results, final answer, error messages, number of steps, and environment state before/after.
- Label failure type and confound type.
- Record whether the Bangla user simulator gave correct, complete, and non-misleading information.
- Briefly describe adjudication or agreement. Put full annotation guidelines in the appendix.

## 5. Results and Diagnostic Analysis

This is the core of the paper. It should receive the most space.

### 5.1 Overall English-Bangla Performance Gap

Must include:

- English success rate, Bangla success rate, absolute gap, and MELR.
- Confidence intervals, effect size, McNemar test, and Holm-corrected significance.
- EN-pass/BN-fail, EN-fail/BN-pass, both-pass, both-fail counts.

### 5.2 Benchmark, Domain, and Model Effects

Must include:

- Results by benchmark, domain/task type, and model.
- Whether one benchmark or domain drives most of the effect.
- Whether the degradation is consistent or isolated.

### 5.3 Failure Taxonomy and Confound Filtering

Must include:

- Failure categories: understanding, planning, wrong tool/action, wrong tool argument, execution/environment, verification, premature abandonment, unclear.
- Confound categories: genuine Bangla issue, translation/localization error, user-simulator error, tool/environment failure, benchmark ambiguity, both-language model weakness.
- Results before and after confound filtering.
- Clear count of how many EN-pass/BN-fail cases remain as genuine Bangla-related failures.

### 5.4 Short Case Studies

Include only 2-3 compact cases. Each must show:

- task goal;
- English outcome;
- Bangla outcome;
- first failure point;
- failure type;
- whether it is a confound.

Long trajectories go to the appendix.

## 6. Discussion

Must include:

- What the findings support: how Bangla affects language-to-action mapping, grounding, tool choice, argument filling, and verification.
- What the findings do not support: not all failures are caused by Bangla; translated benchmarks are not native Bangla tasks; results may not generalize to all models or Bangla varieties.
- Implications for future multilingual agent evaluation.

## 7. Conclusion

One concise paragraph:

- problem;
- method;
- main MELR result;
- main diagnostic finding;
- implication.

Do not introduce new claims.

## Limitations

Must include:

- Limited benchmarks and models.
- Translation quality constraints.
- Bangla variety/dialect limitations.
- User-simulator reliability.
- Tool/environment confounds.
- Human annotation scale.
- Compute and repeated-run limits.
- Limits of translated benchmarks compared with native Bangla task design.

## Ethical Considerations

Must include:

- Fair treatment of Bangla annotators/reviewers.
- Risk of underrepresenting Bangla varieties.
- Data privacy and benchmark release constraints.
- Risk of overgeneralizing model weakness to Bangla speakers.

## References

Must include:

- Multilingual benchmark papers.
- Agent/tool-use benchmark papers.
- Benchmark translation/localization papers.
- Diagnostic failure-analysis papers.
- Statistical testing references if needed.

## Appendices

- Appendix A: source benchmark details, task counts, licenses.
- Appendix B: translation/localization rules and examples.
- Appendix C: validation and annotation guidelines.
- Appendix D: full prompts, model settings, and tool schemas.
- Appendix E: full result tables, MELR, CIs, effect sizes, McNemar/Holm outputs.
- Appendix F: full failure case studies and trajectories.

## Final Acceptance Checklist

- The paper fits within 8-10 main-body pages.
- MELR is defined and used consistently.
- Every metric has a clear denominator.
- Paired English-Bangla evidence supports the main claim.
- EN-pass/BN-fail cases are separated from both-fail cases.
- Confounds are filtered before strong claims.
- Case studies support quantitative findings.
- Limitations are specific and honest.
