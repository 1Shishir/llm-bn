# Upstream code and how to rebuild the working trees

This repo holds **our** work: Bangla task translations, run scripts, patches, raw run outputs, analysis and the paper.
τ²-bench and TheAgentCompany are *not* copied in; clone them at the pinned commit and apply our patches.

| benchmark | upstream | pinned commit | our changes |
|---|---|---|---|
| τ²-bench | https://github.com/sierra-research/tau2-bench | `5bfa7e37b36656b37dc6d022156be6563c1007f3` | `benchmarks/tau2-bench/patches/tau2_core.patch` + files under `tau2-bench/` (overlay) |
| τ²-bench, Bangla variant | same clone, second copy | same | `benchmarks/tau2-bench-bn/patches/tau2_bn_variant.patch` (apply on top of the core patch) |
| TheAgentCompany | https://github.com/TheAgentCompany/TheAgentCompany | `98b68ef82a47690c316f42fddb05baafaab56851` | `benchmarks/TheAgentCompany/patches/run_eval.patch` |

WorkBench (https://github.com/olly-styles/WorkBench, MIT): `benchmarks/WorkBench-bangla-main/WorkBench/` is a modified fork with our Bangla conditions (c0-c6); it is kept in full, MIT licence retained.

## Rebuild example (τ²-bench, English tree)
```bash
REPO=$(pwd)
git clone https://github.com/sierra-research/tau2-bench.git ../tau2-bench-src
cd ../tau2-bench-src && git checkout 5bfa7e37b36656b37dc6d022156be6563c1007f3
git apply $REPO/benchmarks/tau2-bench/patches/tau2_core.patch
cp -r $REPO/benchmarks/tau2-bench/* .      # overlay: bn_levers.py, tasks_*.json, run_*.sh, data/simulations
cp $REPO/.env.example .env      # then add your own key
```
For the Bangla tree make a second copy and also `git apply $REPO/benchmarks/tau2-bench-bn/patches/tau2_bn_variant.patch`.

Analysis scripts under `agent/analysis/` expect the **repo root as cwd** and read `benchmarks/tau2-bench/data/simulations` and `benchmarks/tau2-bench-bn/data/simulations` (both are results-only folders here).
