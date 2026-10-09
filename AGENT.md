# AGENT.md: repo map and working notes

Single place that tracks the whole repository. Read this first (humans and coding agents). Update it when you add, move or retire anything.

## Purpose
Paired English/Bangla evaluation of tool-using LLM agents (COLING 2027 paper). Metric **MELR** = (EN − BN)/EN. Benchmarks: τ²-bench, WorkBench, TheAgentCompany (TAC). Models: `gemma4:31b` (all), `gpt-oss:20b` (τ², WorkBench), via Ollama. 1 trial per cell so far. Current numbers and blockers: [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md), [docs/TASK_TRACKER.md](docs/TASK_TRACKER.md).

## Directory map
| path | contents |
|---|---|
| `docs/` | `PROJECT_STATUS`, `TASK_TRACKER`, `TEAMMATE_HANDOFF` (run pack), `UPSTREAM` (pins + rebuild), `methodology/` (method, failure-analysis pipeline, annotation appendix, paper structure, insert guide) |
| `paper/` | `paper.tex`, `paper.pdf`, `refs.bib`, `make_figs.py` → `figs/`, `figure-sources/`, `literature/` |
| `reports/tau2/` | `TAU2_REFRESH_REPORT` (latest), `REGRADE_REPORT`, `earlier_130task_results` (superseded; kept because the insert guide cites it) |
| `reports/tac/`, `reports/workbench/`, `reports/officebench/`, `reports/capability/` | one report per benchmark/topic, md + pdf |
| `reports/gemma_failure_findings_easy.*` | short plain-language findings |
| `analysis/tau2_refresh/` | latest τ² regrade + stats: `build_current.py` → `stats_current.py`, labels, counts, trace notes, `new_case_traces/` |
| `analysis/tac_analysis/` | `build_tac_runs.py` → `tac_stats.py`, labels, `cases/` per-task EN/BN traces |
| `analysis/work_type/`, `analysis/capability_categories/` | task classification tables and builder |
| `analysis/workbench_log_analysis/` | WorkBench log mining scripts |
| `analysis/inputs/` | two earlier-run tables still read by `tau2_refresh` |
| `translations/` | Bangla task files `bn_*.json`; `scripts/` builds them and holds EN source sets and root-cause scripts |
| `tau2-bench/` | EN side: `patches/`, `bn_levers.py`, task builders, `run_*.sh`, `data/simulations/` |
| `tau2-bench-bn/` | BN side: `patches/`, `data/simulations/` |
| `WorkBench-bangla-main/` | Bangla WorkBench fork, conditions c0-c6, `results/`, failure pipeline |
| `TheAgentCompany/` | `patches/run_eval.patch`, `evaluation/outputs*` |
| `tac-docker/` | Docker harness (Windows), preflight, scripts, `owncloud-14-runs/` |

Upstream code is not stored; see [docs/UPSTREAM.md](docs/UPSTREAM.md).

## Experiment naming
- τ² folders under `tau2-bench*/data/simulations/`: `en100_*`, `bn100_*` (Set 1), `*_inc_*` (incremental), `oss_*` (gpt-oss), `*_add_*`, `gap3*`, `*_fix_*` (reruns). `results.json` is raw; `traces/` readable derivations.
- TAC: `outputs` (EN set 1), `outputs_bn`, `outputs_rc_bn_full`, `outputs_set2`, `outputs_set2_bn`, `outputs_set2_bn_full`.
- WorkBench: `results/c0` (EN), `c1`, `c6` (BN variants); `pilot_*` = 90 tasks, `smoke10_*` = smoke test.

## How to run (from repo root)
1. Rebuild upstream trees: [docs/UPSTREAM.md](docs/UPSTREAM.md).
2. Secrets: see README; all git-ignored.
3. τ²: `tau2-bench/run_en100.sh`, `run_bn100.sh`, `run_oss100.sh` (+ incremental/fix reruns). TAC: `tac-docker/README.md`.
4. Analysis: `python analysis/tac_analysis/build_tac_runs.py && python analysis/tac_analysis/tac_stats.py`; τ²: `build_current.py` then `stats_current.py` (needs the teammate export; set `TEAMMATE_XLSX`).
5. Paper: `cd paper && python make_figs.py && latexmk -pdf paper.tex`.

## Rules
- Never commit secrets, `.env`, `config.toml`, `.venv`, logs, pickles, or remotes containing tokens.
- Raw run outputs are read-only; derive into `analysis/`. Tables in `analysis/` are generated: rerun the script instead of editing.
- No absolute paths in scripts; the repo root is the cwd.
- Labels are single-annotator model labels until native-speaker review; say so in write-ups.
- Superseded material is removed from the tree; recover it from git history (first commit `14cd2e2`).
- A final report goes to `reports/<topic>/` as md + pdf; delete the older version.

## Change log
- 2026-10-10: cleaned for release; removed the 130-task step scripts, step5 review package, v1 paper, draft PDFs and template copies; rebuilt `paper.pdf`, figures and report PDFs; topic-based layout.
