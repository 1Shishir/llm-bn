# Does Bangla break tool-using agents?

Paired English/Bangla evaluation of LLM agents on three benchmarks, with failure-point analysis. Code, translations, raw runs, analysis and paper sources for a COLING 2027 submission.

**Benchmarks:** [τ²-bench](https://github.com/sierra-research/tau2-bench) (customer service with a user simulator), [WorkBench](https://github.com/olly-styles/WorkBench) (office tools), [TheAgentCompany](https://github.com/TheAgentCompany/TheAgentCompany) (long-horizon company tasks).
**Models:** `gemma4:31b`, `gpt-oss:20b` through Ollama.
**Metric:** MELR = (EN − BN) / EN, with McNemar + Holm and bootstrap CIs.

## Findings so far (1 trial per cell, preliminary)
- τ², gemma: EN 56.4% → BN 43.0% (MELR 23.8%, p = 0.005); gpt-oss shows no drop.
- WorkBench: no significant gap for either model.
- TheAgentCompany: EN 39% vs BN 26%, not significant; the one stable gap is a grader artifact.
- A large share of τ² gaps come from the Bangla user simulator, not the agent.

Labels are model-assigned and await native-speaker review.

## Layout
```
docs/                    latest report per benchmark: tau2/ workbench/ tac/ officebench/ cross_benchmark/
                         teammate_instructions/ (run pack, analysis pipeline, setup), PROJECT_STATUS.md
paper/                   paper.tex + paper.pdf, figs/, refs.bib, literature/
analysis/                raw analysis per benchmark: tau2/ workbench/ tac/ cross_benchmark/
translations/            Bangla task files (bn_*.json) and the scripts that built them
tau2-bench/              τ²-bench English side: patches, Bangla levers, run scripts, raw runs
tau2-bench-bn/           τ²-bench Bangla side: variant patch, raw runs
WorkBench-bangla-main/   Bangla WorkBench fork: conditions c0-c6, results, failure pipeline
TheAgentCompany/         patch and per-task run outputs
tac-docker/              Docker harness for TheAgentCompany (Windows)
AGENT.md                 full repo map and conventions
```

## Where to start
| you want to... | go to |
|---|---|
| read the latest results (one folder per benchmark) | [docs/](docs/): `tau2/`, `workbench/`, `tac/`, `officebench/`, `cross_benchmark/` |
| see status and open tasks | [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md), [docs/tau2/TASK_TRACKER.md](docs/tau2/TASK_TRACKER.md) |
| follow instructions (run pack, analysis pipeline, setup) | [docs/teammate_instructions/](docs/teammate_instructions/) |
| rerun the analysis | [analysis/](analysis/): one folder per benchmark |
| write or build the paper | [paper/](paper/) |
| review Bangla translations | [translations/](translations/) |

## Reproduce
1. Clone upstream benchmarks at pinned commits and apply patches: [docs/teammate_instructions/UPSTREAM.md](docs/teammate_instructions/UPSTREAM.md).
2. Add your API key: copy `.env.example` to `tau2-bench/.env` and `tau2-bench-bn/.env`, and `tac-docker/config.toml.example` to `TheAgentCompany/evaluation/config.toml`.
3. Run scripts from the repo root (see [AGENT.md](AGENT.md)).

## Collaborating
Branch from `main`, keep commits small, open a PR. Never commit `.env`, `config.toml`, `.venv` or a git remote URL that contains a token. Raw run outputs are read-only: derive into `analysis/`.

## Licence
Add a licence for our code and data before publishing. Upstream projects keep their own licences.
