#!/usr/bin/env bash
set -u; cd "$(dirname "$0")"; export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LOG=scratch_retailfix.log; : > "$LOG"
src="data/tau2/domains/retail/tasks.json"; fx="data/tau2/domains/retail/tasks_fix.json"; bak="data/tau2/domains/retail/tasks.rfixbak"
cp "$src" "$bak"; cp "$fx" "$src"
echo ">>> $(date '+%H:%M:%S') retail fix N=17 concurrency=1" | tee -a "$LOG"
uv run tau2 run --domain retail --agent-llm openai/gemma4:31b --user-llm openai/gemma4:31b \
  --num-tasks 17 --num-trials 1 --max-concurrency 1 --save-to en_fix_retail 2>&1 | tee -a "$LOG"
cp "$bak" "$src"; rm -f "$bak"
echo "<<< $(date '+%H:%M:%S') DONE retail fix (tasks.json restored)" | tee -a "$LOG"
