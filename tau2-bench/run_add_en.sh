#!/usr/bin/env bash
set -u; cd "$(dirname "$0")"; export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LOG=scratch_add_en.log; : > "$LOG"
src="data/tau2/domains/telecom/tasks.json"; add="data/tau2/domains/telecom/tasks_add.json"; bak="data/tau2/domains/telecom/tasks.addbak"
cp "$src" "$bak"; cp "$add" "$src"
echo ">>> $(date '+%H:%M:%S') telecom ADD N=24 concurrency=2" | tee -a "$LOG"
uv run tau2 run --domain telecom --agent-llm openai/gemma4:31b --user-llm openai/gemma4:31b \
  --num-tasks 24 --num-trials 1 --max-concurrency 2 --save-to en_add_telecom 2>&1 | tee -a "$LOG"
cp "$bak" "$src"; rm -f "$bak"
echo "<<< $(date '+%H:%M:%S') DONE telecom ADD (restored)" | tee -a "$LOG"
