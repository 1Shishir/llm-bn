# COLING 2027 Paper Structure Guide V2

Proposed title: **BanglaAgentEval: Diagnosing Failure Dynamics in Bangla Tool-Using Language Agents**

This is the **compact failure-dynamics version**. It adopts the strongest lesson from the ACL paper *Dissecting Failure Dynamics in Large Language Model Reasoning*: do not only report lower Bangla performance; show **where the trajectory first breaks and how the error propagates**.

This version can fit within **8-10 pages** if full tables, prompts, annotation rules, translation examples, and long trajectories are moved to appendices.

## Page Budget

- Abstract: 0.25 page
- 1. Introduction: 1 page
- 2. Related Work: 0.75 page
- 3. Benchmark Suite and Validation: 1.25 pages
- 4. Experimental Design: 1.25 pages
- 5. Empirical Findings and Failure Dynamics: 3 pages
- 6. Discussion: 0.75 page
- 7. Conclusion: 0.25 page
- Limitations: 0.5 page
- Ethical Considerations: 0.25 page

## Global Rules

1. Frame the paper as **failure-dynamics analysis**, not only benchmark translation.
2. Define **MELR** once and use it as the main degradation metric.
3. Prioritize paired English-Bangla evidence.
4. Treat EN-pass/BN-fail cases as the cleanest signal.
5. Identify the first failure point in Bangla trajectories when possible.
6. Filter translation, user-simulator, tool, environment, and benchmark confounds.
7. Use case studies only as compact illustrations of quantitative findings.

## Abstract

Must include:

- Problem: English-only agent evaluation may hide reliability failures for Bangla users.
- Gap: multilingual evaluation rarely diagnoses interactive tool-use trajectories.
- Method: paired English-Bangla evaluation over localized agent benchmarks.
- Metric: task success, MELR, paired tests, and failure-onset analysis.
- Main result: overall degradation and strongest repeated failure pattern.
- Caution: confound filtering for translation, user simulator, tools, and environment.

## 1. Introduction

Must include:

- Why tool-using agents need multilingual evaluation.
- Why Bangla is under-tested.
- Main question: when English succeeds but Bangla fails, where does the agent trajectory first break?
- Short paired-design explanation.
- Contributions:
  - Bangla localized agent evaluation suite.
  - MELR-based English-Bangla degradation measurement.
  - Failure-onset and failure-taxonomy analysis.
  - Confound-filtered evidence across benchmarks/models.
- Short preview of findings.

## 2. Related Work

Use three short paragraphs:

1. Multilingual and low-resource benchmarks: MEGA, SeaEval, P-MMEval, IberoBench, AraDiCE, and similar work.
2. Tool-using agent and user-simulator benchmarks.
3. Diagnostic and failure-dynamics analysis, including the ACL failure-dynamics paper.

End with the difference: this paper studies **Bangla tool-use trajectory failures using paired English-Bangla evaluation**.

## 3. Benchmark Suite and Validation

Purpose: explain the evaluation object without spending too many pages.

### 3.1 Source Benchmarks and Conditions

Must include:

- Source benchmarks, domains, task counts, and task types.
- English baseline and Bangla condition.
- What stays identical across languages.
- Task inclusion/exclusion criteria.

### 3.2 Translation, Localization, and Human Validation

Must include:

- What was translated and what was preserved.
- Protected tokens: tool names, IDs, enums, database keys, canonical values.
- Mapping from Bangla localized values to executable forms.
- Human validation categories: adequacy, fluency, terminology, executable-token preservation, user-simulator correctness, and answerability.

Move long examples and full guidelines to appendices.

## 4. Experimental Design

Purpose: make the results reproducible and statistically credible.

### 4.1 Models, Agents, Runs, and Logs

Must include:

- Models, versions, providers, and dates.
- Agent framework, prompts, decoding settings, max steps, retry rules, and tool-call settings.
- Benchmarks, run counts, and repeated-run policy.
- Logged trajectory fields: user message, model outputs, tool calls, tool arguments, tool results, final answer, errors, steps, and environment state.

### 4.2 Metrics, Tests, and Controls

Must include:

- Task success or final-state success.
- MELR: English-to-Bangla relative loss in task success on the same paired task set.
- Absolute English-Bangla gap.
- Completion/coverage rate.
- EN-pass/BN-fail, EN-fail/BN-pass, both-pass, both-fail counts.
- McNemar test, Holm correction, confidence intervals, and effect sizes.
- Controls for translation, user-simulator, tool, and environment failures.

## 5. Empirical Findings and Failure Dynamics

This is the core section. It combines results, failure analysis, robustness, and short cases so the paper stays within 8-10 pages.

### 5.1 Overall English-to-Bangla Degradation

Must include:

- English success rate, Bangla success rate, absolute gap, and MELR.
- Confidence intervals, effect size, and paired significance tests.
- EN-pass/BN-fail, EN-fail/BN-pass, both-pass, both-fail counts.

### 5.2 Where Bangla Trajectories First Break

Must include:

- For EN-pass/BN-fail cases, identify the first failure point.
- Use compact categories:
  - instruction understanding;
  - entity/value grounding;
  - planning;
  - tool selection;
  - tool-argument construction;
  - tool execution;
  - verification;
  - final response.
- Report counts/proportions in one table or figure.

### 5.3 Failure Types and Confound Filtering

Must include:

- Failure taxonomy counts.
- Confound taxonomy counts.
- Results before and after removing translation, user-simulator, tool, environment, and benchmark-ambiguity confounds.
- Final number of genuine Bangla-related EN-pass/BN-fail cases.

### 5.4 Cross-Benchmark, Cross-Model, and Case Evidence

Must include:

- Which patterns repeat across benchmarks/models.
- Whether one benchmark/domain/model drives the effect.
- 2-3 very short case studies showing task goal, English outcome, Bangla outcome, first failure point, failure type, and confound decision.

Put long trajectories and full per-task tables in appendices.

## 6. Discussion

Must include:

- What the findings support: Bangla can affect language-to-action mapping, grounding, tool choice, argument filling, and verification.
- What the findings do not support: not every Bangla failure is language-caused; translated benchmarks are not native Bangla tasks; results may not generalize to all Bangla varieties, models, or agent frameworks.
- Implications for multilingual agent evaluation: use paired comparisons, trajectory logging, failure-onset analysis, and confound filtering.

## 7. Conclusion

One concise paragraph:

- problem;
- method;
- main MELR result;
- main failure-dynamics finding;
- implication.

Do not introduce new claims.

## Limitations

Must include:

- Limited benchmarks and models.
- Translation quality constraints.
- Bangla variety/dialect limitations.
- User-simulator reliability.
- Tool/environment confounds.
- Annotation scale.
- Compute and repeated-run limits.
- Limits of translated benchmarks compared with native Bangla task design.

## Ethical Considerations

Must include:

- Fair treatment of Bangla annotators/reviewers.
- Risk of underrepresenting Bangla varieties.
- Data privacy and benchmark release constraints.
- Risk of overgeneralizing model failures to Bangla speakers.

## References

Must include:

- Multilingual benchmark papers.
- Agent/tool-use benchmark papers.
- Benchmark translation/localization papers.
- Diagnostic and failure-dynamics papers.
- Statistical testing references if needed.

## Appendices

- Appendix A: source benchmark details and task counts.
- Appendix B: translation/localization rules and examples.
- Appendix C: human validation and annotation guidelines.
- Appendix D: prompts, model settings, and tool schemas.
- Appendix E: full results, MELR, CIs, effect sizes, McNemar/Holm tables.
- Appendix F: full failure trajectories and case studies.

## Final Acceptance Checklist

- Main paper fits within 8-10 pages.
- Paper is framed as failure-dynamics analysis, not only translation.
- MELR is defined and used consistently.
- EN-pass/BN-fail cases are separated from both-fail cases.
- First failure point is analyzed where possible.
- Confounds are filtered before strong claims.
- Case studies support quantitative results.
- Limitations are specific and honest.
