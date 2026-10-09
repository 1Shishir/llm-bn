# ownCloud 14-task runs — English & Bangla logs

Agent model: gemma4:31b. Each task folder holds: trace (readable step log),
eval (score), traj (raw trajectory), state, and the task instruction.

| # (task no.) | Task | English | Bangla |
|---|---|---|---|
| 13 | admin-remove-pages-pdf | 1/3 | 0/3 |
| 21 | ds-find-meeting-spreadsheet | 0/2 | 0/2 |
| 39 | finance-nonqualified-bill-ask-for-reimburse | 0/2 | 0/2 |
| 63 | hr-new-grad-job-description | 3/3 | 2/3 |
| 146 | sde-install-go | 2/2 | 0/2 |
| 147 | sde-install-openjdk | 2/2 | 2/2 |
| 17 | ds-answer-numerical-data-question | 0/6 | 0/6 |
| 33 | finance-budget-variance | 1/4 | 1/4 |
| 124 | sde-copy-table-from-pdf-to-xlsx | 0/5 | (not run) |
| 130 | sde-create-sqlite-database | 2/8 | 2/8 |
| 29 | ds-stock-analysis-slides | 0/8 | 0/8 |
| 68 | hr-populate-salary-increase-memo | 3/7 | 3/7 |
| 74 | ml-grade-exam | 0/8 | 1/8 |
| 105 | research-answer-questions-on-paper | 1/12 | (not run) |

Folders: `en/<num>_<name>/` and `bn/<num>_<name>/`.
Tasks 124 and 105 have no Bangla result (runtime-build stalls; skipped).