# Paper-Ready Insert Guide: τ²-bench Bangla Analysis

How to use: each block says **WHERE** in `COLING_2027.pdf` (your `.tex`) to put it and **WHAT** to paste. Text is written in paper style with LaTeX syntax (`\citep`, `\ref`). Replace citation keys with your `.bib` keys. Do not touch the teammate's OfficeBench text.

Naming used throughout: **EN** = English, **BN** = Bangla, **MELR** = Multilingual Error-Loss Rate, `(EN − BN)/EN`.

---

## 0. Placement map (at a glance)

| Block | Put it in | Replaces |
|---|---|---|
| A | Abstract (add 2–3 sentences) | the empty "Abstract" placeholder |
| B | 1 Introduction (contribution bullets) | the empty "Introduction" |
| C | 2 Literature Review (one paragraph, end of section) | add after the "Validity and failure attribution" paragraph |
| D | 3 Methodology → new 3.x | the empty "Methodology" |
| E | 4 Result and Evaluation → new 4.x "τ²-bench" | add after the teammate's 4.1 block |
| F | Discussion / Conclusion | placeholder |
| G | Limitations | replace the template text under "Limitations" |
| H | Appendix | replace "A Example Appendix" |

Figures to put in `paper/figures/`: Fig. 1 `success-by-language.svg`, Fig. 2 `melr-by-domain.svg` (appendix), Fig. 3 `confound-counts.svg`, Fig. 4 `melr-before-after.svg` (regenerate with Table 4 values), Fig. 5 new (values given in Block E).

---

## A. Abstract (add these sentences)

> We study how Bangla localization affects tool-using agents on τ²-bench, using 130 tasks paired across English and Bangla for two open models (gemma4-31b and gpt-oss). Gemma shows a 13.8-point drop (55.4% to 41.5%, MELR 25.0%, McNemar $p=0.006$), while gpt-oss shows none (36.9% vs. 38.5%). Trace-level analysis of all 520 runs shows that failures concentrate in a few types shared by both models: entity grounding during authentication, argument fidelity on write calls, and reduced lookup, rather than tool syntax. Part of the measured gap comes from the evaluation setup (user-simulator termination and untranslated identifiers); a symmetric artifact filter reduces gemma's gap from 14 to about 10 points. We argue that cross-lingual agent evaluation needs paired trace audits, not only aggregate success rates.

---

## B. Introduction (contribution bullets)

> Our contributions are:
> \begin{itemize}
> \item A paired English--Bangla evaluation of tool-using agents on τ²-bench (airline, retail, telecom, banking), with MELR, paired tests, and Holm correction.
> \item A run-level trace analysis showing that Bangla failures concentrate in entity grounding (authentication), write-argument fidelity, and reduced lookup, consistently across two models.
> \item A quantification of evaluation artifacts (user-simulator early termination, untranslated identifiers, string-match checks) and a symmetric filtering protocol, showing that one-sided filtering biases the comparison toward Bangla.
> \end{itemize}

---

## C. Literature Review (add one paragraph)

> \paragraph{User-simulator validity.} Interactive benchmarks such as $\tau^2$-bench use an LLM user simulator that can itself fail, for example by ending the dialogue early or leaking internal identifiers. Prior validity audits \citep{zhu2025,shao2026} show that such setup issues can dominate reported scores, but they are studied in English. We test the same concern cross-lingually and find that the English baseline is also affected, with the Bangla condition amplifying it.

---

## D. Methodology (new subsection)

**Section title:** `\subsection{Paired Bangla $\tau^2$-bench Evaluation}`

> \textbf{Tasks and conditions.} We use $\tau^2$-bench tasks from four domains (airline, retail, telecom, banking). Each task is run in English and in a Bangla-localized version with the same tools, policies, database, and evaluation checks. We analyze the 130 tasks (48 airline, 41 retail, 27 telecom, 14 banking) that are gradeable in all four conditions: gemma4-31b and gpt-oss, each in EN and BN. Runs ending in an infrastructure error are excluded. We run one trial per task. The user simulator is the same model for all conditions.
>
> \textbf{Metrics.} A run succeeds if its reward is $\ge 1.0$. We report success rate per language, the absolute gap, and MELR $=(\text{EN}-\text{BN})/\text{EN}$ with 95\% bootstrap confidence intervals. Significance uses the exact McNemar test on discordant pairs (EN-pass/BN-fail vs.\ EN-fail/BN-pass), with Holm correction across domain--model tests.
>
> \textbf{Trace analysis.} For every EN-pass/BN-fail pair (47 model--task pairs, 40 unique tasks) we manually annotated the first failure point, failure type, and a confound label (user-simulator error, translation/localization error, benchmark ambiguity, tool/environment failure, general model weakness, or genuine Bangla-related agent failure). A second reviewer relabeled 14 pairs (artifact-vs-agent agreement 12/14, $\kappa=0.71$; exact label agreement 57\%, $\kappa=0.39$), so we report the coarse artifact-vs-agent split and use fine labels only for diagnosis. In addition, we mined all 520 runs automatically for authentication failures, tool-call counts, action-check mismatches, and premature `\#\#\#STOP\#\#\#` termination.

---

## E. Result and Evaluation (new subsection `\subsection{$\tau^2$-bench: Bangla vs.\ English}`)

### E.1 Overall degradation  → paste text + Table 1 (+ Fig. 1)

> Table~\ref{tab:overall} shows paired results. Gemma4-31b degrades from 55.4\% (EN) to 41.5\% (BN), a 13.8-point gap (MELR 25.0\%, 95\% CI [9.1, 39.4], $p=0.006$; Holm-adjusted $p=0.013$). The drop replicates on the full 435-task gemma set (MELR 24.2\%, $p<0.001$). Gpt-oss shows no overall drop (36.9\% vs.\ 38.5\%, $p=0.871$). The gemma gap is larger than the gpt-oss gap by 15.4 points (paired bootstrap 95\% CI [2.3, 27.7], $p=0.021$), so the size of the degradation is model-dependent. By domain, gemma drops in airline (64.6$\to$43.8) and retail (73.2$\to$51.2), but these effects do not survive Holm correction; telecom goes the other way for both models (Appendix, Table~\ref{tab:domain}).

```latex
\begin{table}[t]
\centering\small
\begin{tabular}{lrrrrrr}
\toprule
Model & EN & BN & Gap & MELR & PF/FP & $p$ \\
\midrule
gemma4-31b & 55.4 & 41.5 & 13.8 & 25.0\% & 29/11 & 0.006 \\
gpt-oss    & 36.9 & 38.5 & $-$1.5 & $-$4.2\% & 18/20 & 0.871 \\
\bottomrule
\end{tabular}
\caption{Paired success (\%) on 130 tasks. PF = EN-pass/BN-fail, FP = EN-fail/BN-pass; $p$ from exact McNemar.}
\label{tab:overall}
\end{table}
```

**Fig. 1 caption:** `Task success by language and model on the 130 paired tasks.` (file: `figures/success-by-language.svg`)

### E.2 Shared failure types  → paste text + Table 2 + Fig. 5 (new)

> We mined all 520 runs and compared failure types between languages, pooling both models. Three types increase in Bangla (Table~\ref{tab:types}).
>
> \textbf{Entity grounding in authentication.} Among runs that call the name/ZIP lookup, ``user not found'' occurs in 18 of 65 Bangla runs versus 4 of 68 English runs, and 14 of the 18 Bangla runs end in task failure. The mechanism differs across models but the type is the same: gemma passes the raw user identifier as the name (e.g., \texttt{last\_name="kovacs\_8020"}; 5 Bangla tasks, 0 English), whereas gpt-oss passes Bengali-script names to a database that stores Latin names. Neither model recovers reliably by falling back to the email or splitting the identifier (4 of 18 Bangla runs recovered).
>
> \textbf{Argument fidelity on write tools.} Bangla runs more often call the correct write tool with wrong arguments (103 vs.\ 72 action mismatches), such as an invented ``2 free bags'' or a fabricated order identifier. The increase is larger for gemma (18$\to$38) than gpt-oss (54$\to$65).
>
> \textbf{Reduced lookup.} Bangla agents make fewer read calls per run (gemma 5.45$\to$4.70, $p=0.003$; gpt-oss 4.78$\to$4.12, n.s.) but the same number of write calls, i.e., they act as often but verify less.
>
> These failures are action-level: about 95\% of failed runs fail database/action checks, and communicate-check failures are rare (9 EN vs.\ 12 BN runs). Tool syntax is almost never the issue (Bengali characters appear in only 5 gpt-oss tool calls). We therefore describe the effect as reduced reliability of constraint selection and entity grounding, and make no claim about reasoning effort: completion tokens are similar across languages for gemma (median BN/EN ratio 1.12).

```latex
\begin{table}[t]
\centering\small
\begin{tabular}{lrrrr}
\toprule
Failure type & EN & BN & gemma & gpt-oss \\
\midrule
Auth.\ ``user not found'' (runs)  & 4  & 18  & 0$\to$9  & 4$\to$9 \\
Recovered after failed lookup     & 1/4 & 4/18 & --/--   & 1/4$\to$0/9 \\
Wrong-argument write calls        & 72 & 103 & 18$\to$38 & 54$\to$65 \\
Read calls per run (mean)         & 5.1 & 4.4 & 5.45$\to$4.70 & 4.78$\to$4.12 \\
Premature STOP (runs)             & 30 & 41  & 13$\to$21 & 17$\to$20 \\
\bottomrule
\end{tabular}
\caption{Failure types in Bangla vs.\ English, pooled over both models (520 runs).}
\label{tab:types}
\end{table}
```

**Fig. 5 (create, grouped bars, 2 panels):** *Panel a:* auth failure runs EN vs BN per model (gemma 0/9, gpt-oss 4/9). *Panel b:* wrong-argument write calls EN vs BN per model (gemma 18/38, gpt-oss 54/65).
**Caption:** `Failure types that increase in Bangla for both models: (a) failed authentication lookups, (b) write calls with wrong arguments.`

### E.3 Evaluation artifacts  → paste text + Table 3 + Fig. 3 + Fig. 4

> Of the 47 EN-pass/BN-fail pairs, manual adjudication attributes 25 (53\%) to the Bangla user simulator, 17 (36\%) to general model weakness, 3 (6\%) to genuine Bangla-related agent failures, and 1 each to translation error and benchmark ambiguity (Fig.~\ref{fig:confound}). The dominant simulator pattern is early termination: the simulated user emits \texttt{\#\#\#STOP\#\#\#} in the same message as its confirmation, so the agent never executes the required write. Other patterns are identifiers presented as names, role reversal, and changed task constraints.
>
> Two checks limit how far this can be pushed. First, early termination is not Bangla-specific: it occurs in 13 English and 21 Bangla gemma runs (17 and 20 for gpt-oss), so the English baseline is also contaminated. Second, a filter that removes only EN-pass/BN-fail artifacts is one-sided and biases the comparison toward Bangla (it turns gpt-oss into a significant Bangla \emph{gain}, $p=0.019$). Applying a symmetric filter (drop a task if either language has early termination) leaves gemma at 60.6\% EN vs.\ 50.0\% BN ($p=0.061$) and gpt-oss at 42.6\% vs.\ 47.5\% ($p=0.473$), i.e., about 10 points of gemma gap remain (Table~\ref{tab:filter}). Evaluation artifacts thus explain a substantial part of the raw gap, but not all of it.

```latex
\begin{table}[t]
\centering\small
\begin{tabular}{llrrrrr}
\toprule
Setting & Model & $n$ & EN & BN & PF/FP & $p$ \\
\midrule
All tasks            & gemma & 130 & 55.4 & 41.5 & 29/11 & 0.006 \\
Symmetric filter     & gemma & 104 & 60.6 & 50.0 & 20/9  & 0.061 \\
One-sided (manual)   & gemma & 116 & 50.0 & 46.6 & 15/11 & 0.557 \\
All tasks            & gpt-oss & 130 & 36.9 & 38.5 & 18/20 & 0.871 \\
Symmetric filter     & gpt-oss & 101 & 42.6 & 47.5 & 13/18 & 0.473 \\
\bottomrule
\end{tabular}
\caption{Effect of removing early-termination artifacts. The one-sided filter removes only EN-pass/BN-fail cases and is shown for comparison.}
\label{tab:filter}
\end{table}
```

**Fig. 3 caption:** `Confound labels for the 47 EN-pass/BN-fail pairs (manual adjudication).` (`figures/confound-counts.svg`)
**Fig. 4 caption:** `MELR before and after symmetric artifact filtering.` (`figures/melr-before-after.svg`; **regenerate with Table~\ref{tab:filter} values**)

### E.4 Short case studies  → paste 2 cases (3–4 lines each)

> \textbf{Identifier used as name (retail task 6, gemma).} The Bangla scenario keeps the identifier \texttt{mei\_kovacs\_8020} as the user's name. The agent calls \texttt{find\_user\_id\_by\_name\_zip(first\_name="mei", last\_name="kovacs\_8020")}, receives ``User not found'', and never tries the identifier directly. In English the simulator says ``Mei Kovacs'' and the task succeeds.
>
> \textbf{Policy hierarchy (airline task 9, gemma).} English refuses to cancel reservation NQNU5R because the flights have already departed; Bangla notices the business-class cabin and cancels anyway, a genuine constraint-selection failure.

### E.5 Cross-model consistency  → one paragraph

> The two models mostly fail on different tasks: both pass 38 tasks in English and 27 in Bangla, and they disagree on 44 (EN) and 50 (BN) tasks. Only 13 tasks are EN-pass/BN-fail for both models (7 retail, 5 telecom, 1 airline). Claims should therefore be made per failure type rather than per model.

---

## F. Discussion / Conclusion

> \textbf{Discussion.} Our results support three points. (i) Bangla degrades tool-agent performance in a model-dependent way. (ii) The failures that do appear are concentrated in grounding names and identifiers and in filling write arguments, not in tool syntax. (iii) A meaningful share of apparent degradation comes from the evaluation setup, so paired comparisons without trace audits can mislead in both directions. We do not claim that Bangla reduces reasoning effort or that a specific architecture is responsible; the study measures behavior.
>
> \textbf{Conclusion.} On 130 paired $\tau^2$-bench tasks, Bangla causes a significant drop for gemma4-31b (MELR 25.0\%) but not for gpt-oss. Across both models, failures concentrate in entity grounding during authentication, write-argument fidelity, and reduced lookup. A symmetric artifact filter reduces but does not remove the gap, which argues for trace-level validity checks in multilingual agent evaluation.

---

## G. Limitations (replace template text)

> Our study uses one trial per task, so run-to-run noise is not estimated, and some tasks share a user (e.g., several retail tasks use the same account), making McNemar $p$-values optimistic. The 130-task set is dominated by airline and retail; telecom and banking are small, and per-domain effects do not survive Holm correction. Our artifact filter covers only early termination automatically, and manual labels have modest fine-grained agreement ($\kappa=0.39$). The wrong-argument and reduced-lookup counts are not yet fully separated from simulator-caused cases. Translated benchmarks are not native Bangla tasks, and results may not generalize to other models or agent frameworks.

---

## H. Appendix (replace "A Example Appendix")

| Appendix | Content | Source |
|---|---|---|
| A. Domain results | Per-domain table (below) | `earlier_130task_results.md`, Table 2 |
| B. Confound classification | Table with counts by domain and model | Table 4 of the md |
| C. Additional observations | user-simulator drift (gpt-oss 69/130 BN runs mostly English, no success loss); gpt-oss agent replies in English in 22/130 BN runs (12 passed); telecom favors Bangla for both models; Bangla turns shorter in words | md, "Other Interesting Findings" |
| D. Annotation rules and second-review agreement | rules + $\kappa$ values | `appendix_annotation_and_trajectories.md` |
| E. Case studies | Cases A--E in full | md + appendix file |

```latex
\begin{table}[t]
\centering\small
\begin{tabular}{llrrrrr}
\toprule
Domain & Model & $n$ & EN & BN & PF/FP & $p$ \\
\midrule
Airline & gemma   & 48 & 64.6 & 43.8 & 12/2 & 0.013 \\
Airline & gpt-oss & 48 & 39.6 & 45.8 & 3/6  & 0.508 \\
Retail  & gemma   & 41 & 73.2 & 51.2 & 11/2 & 0.022 \\
Retail  & gpt-oss & 41 & 43.9 & 26.8 & 10/3 & 0.092 \\
Telecom & gemma   & 27 & 29.6 & 37.0 & 5/7  & 0.774 \\
Telecom & gpt-oss & 27 & 29.6 & 51.9 & 5/11 & 0.210 \\
Banking & gemma   & 14 & 21.4 & 14.3 & 1/0  & 1.000 \\
Banking & gpt-oss & 14 & 21.4 & 21.4 & 0/0  & 1.000 \\
\bottomrule
\end{tabular}
\caption{Per-domain paired results. No per-domain effect survives Holm correction.}
\label{tab:domain}
\end{table}
```

---

## Checklist before pasting

1. Replace citation keys (`zhu2025`, `shao2026`) with your actual `.bib` keys, and add a $\tau^2$-bench citation where first mentioned.
2. Regenerate Fig. 4 and create Fig. 5 with the values above.
3. Table 2 note: the pooled EN/BN "Read calls per run" values (5.1, 4.4) are the means of the two models' means; recompute from raw runs if you want exact pooled values.
4. Verify the wrong-argument and reduced-lookup numbers against simulator-caused cases before presenting them as headline results.
5. Keep numbers identical between abstract, tables, and text (all values above come from `earlier_130task_results.md` and the raw-log re-mining).
