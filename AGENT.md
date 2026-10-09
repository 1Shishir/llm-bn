# AGENT.md: repo map and working notes

Single place that tracks the whole repository. Read this first (humans and coding agents). Update it when you add, move or retire anything.

## Purpose
Paired English/Bangla evaluation of tool-using LLM agents (COLING 2027 paper). Metric **MELR** = (EN − BN)/EN. Benchmarks: τ²-bench, WorkBench, TheAgentCompany (TAC). Models: `gemma4:31b` (all), `gpt-oss:20b` (τ², WorkBench), via Ollama. 1 trial per cell so far. Current numbers and blockers: [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md), [docs/TASK_TRACKER.md](docs/TASK_TRACKER.md).

## Directory map
| path | what lives there |
|---|---|
| `docs/` | status, task tracker, teammate run pack, upstream pins, short failure findings |
| `paper/` | LaTeX (`coling_final/`), ACL template (`COLING_2027/`), method notes, figures, `analysis/` reports (WorkBench, OfficeBench, τ² results PDF) |
| `analysis/` | paired tables, stats, labelling; `tau2_refresh/` (latest τ² numbers), `tac_analysis/` (TAC numbers and case traces) |
| `bn_work/` | Bangla task translations (`bn_*.json`), source EN sets, early root-cause scripts |
| `tau2-bench/` | EN side: patches, `bn_levers.py`, task builders, `run_*.sh`, `data/simulations/` |
| `tau2-bench-bn/` | BN side: variant patch, `data/simulations/` |
| `WorkBench-bangla-main/` | Bangla WorkBench fork (`WorkBench/`), conditions c0-c6, `results/`, failure pipeline |
| `TheAgentCompany/` | `patches/run_eval.patch`, `evaluation/outputs*` per-task results |
| `tac-docker/` | Docker harness (Windows), preflight, run scripts, `owncloud-14-runs/`, `bn/tasks` |

Upstream code is not stored here: [docs/UPSTREAM.md](docs/UPSTREAM.md).

## Experiment naming
- τ² folders under `*/data/simulations/`: `en100_*`, `bn100_*` (Set 1), `*_inc_*` (incremental), `oss_*` (gpt-oss), `*_add_*` (extra telecom), `gap3*`, `*_fix_*` (reruns after fixes). `results.json` is raw; `traces/` are readable derivations (`make_traces.py`).
- TAC outputs: `outputs` (EN set 1), `outputs_bn`, `outputs_rc_bn_full` (BN reruns), `outputs_set2`, `outputs_set2_bn`, `outputs_set2_bn_full`.
- WorkBench: `results/c0` (EN), `c1`, `c6` (BN variants); `pilot_*` = 90 tasks, `smoke10_*` = smoke test.

## How to run (from repo root)
1. Rebuild upstream trees: [docs/UPSTREAM.md](docs/UPSTREAM.md).
2. Secrets: `.env.example` → `tau2-bench/.env`, `tau2-bench-bn/.env`; `tac-docker/config.toml.example` → `TheAgentCompany/evaluation/config.toml`. All git-ignored.
3. τ²: `tau2-bench/run_en100.sh`, `run_bn100.sh`, `run_oss100.sh` (siblings for incremental/fix reruns). TAC: `tac-docker/README.md`.
4. Analysis: `analysis/tau2_refresh/build_current.py` then `stats_current.py`; TAC: `analysis/tac_analysis/build_tac_runs.py`, `tac_stats.py`.

## Rules
- Never commit secrets, `.env`, `config.toml`, `.venv`, logs, pickles, or git remote URLs containing tokens.
- Do not edit raw run outputs (`data/simulations/`, `evaluation/outputs*`, `results/`); derive into `analysis/`.
- No absolute paths in scripts; the repo root is the cwd.
- Labels are single-annotator model labels until native-speaker review; say so in write-ups.
- Answer keys stay out of the repo.

## Change log
- 2026-10-10: cleaned for public release. Removed upstream clones and duplicates (second WorkBench clone, `tau2-bench-bn` source copy), logs, `old_results/`, draft PDFs, key files; added patches, `README.md`, this file.
