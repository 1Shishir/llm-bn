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

Details: [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md). Labels are model-assigned and await native-speaker review.

## Repository layout
```
docs/                  status, tracker, upstream pins, run pack
paper/                 manuscript sources, figures, reports
analysis/              scripts, tables, reports
bn_work/               Bangla translations
tau2-bench/            EN patches, task builders, run scripts, EN runs
tau2-bench-bn/         BN variant patch, BN runs
WorkBench-bangla-main/ Bangla WorkBench fork, conditions c0-c6, results
TheAgentCompany/       patch + per-task outputs
tac-docker/            Docker harness for TheAgentCompany
AGENT.md               full repo map and conventions
```

## Reproduce
1. Clone the upstream benchmarks at the pinned commits and apply the patches: [docs/UPSTREAM.md](docs/UPSTREAM.md).
2. Add your API key: copy `.env.example` to `tau2-bench/.env` and `tau2-bench-bn/.env`, and `tac-docker/config.toml.example` to `TheAgentCompany/evaluation/config.toml`.
3. Run scripts from the repo root (see [AGENT.md](AGENT.md)).

## Licence
Add a licence for our code and data before publishing. Upstream projects keep their own licences.
