#!/usr/bin/env bash
# Re-run the Bangla sets that came back as infrastructure errors (quota): retail (40)
# + telecom inc (45) + telecom add (24). airline(25) and banking(40) are already clean.
# Levers on -> run (swap/restore tasks.json) -> levers off -> traces.
set -u
cd "$(dirname "$0")"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LOG=scratch_bn_rerun.log
: > "$LOG"

run_set() {
  local domain="$1"; local taskfile="$2"; local n="$3"; local save="$4"; shift 4
  local src="data/tau2/domains/$domain/tasks.json"
  local tf="data/tau2/domains/$domain/$taskfile"
  local bak="data/tau2/domains/$domain/tasks.enrun.bak"
  cp "$src" "$bak"; cp "$tf" "$src"
  echo "=================================================================" | tee -a "$LOG"
  echo ">>> $(date '+%H:%M:%S')  BN $domain file=$taskfile N=$n -> $save" | tee -a "$LOG"
  uv run tau2 run --domain "$domain" \
    --agent-llm openai/gemma4:31b --user-llm openai/gemma4:31b \
    --num-tasks "$n" --num-trials 1 --max-concurrency 2 \
    --save-to "$save" "$@" 2>&1 | tee -a "$LOG"
  cp "$bak" "$src"; rm -f "$bak"
  echo "<<< $(date '+%H:%M:%S')  DONE $domain (restored)" | tee -a "$LOG"
}

python bn_levers.py on 2>&1 | tee -a "$LOG"
run_set retail  tasks_inc_bn.json 40 bn_inc_retail
run_set telecom tasks_inc_bn.json 45 bn_inc_telecom
run_set telecom tasks_add_bn.json 24 bn_add_telecom
python bn_levers.py off 2>&1 | tee -a "$LOG"

echo ">>> traces" | tee -a "$LOG"
python make_traces.py bn_inc_airline bn_inc_retail bn_inc_telecom bn_inc_banking bn_add_telecom 2>&1 | grep -viE "isn't mapped" | tee -a "$LOG"
echo ">>> BN RERUN DONE $(date '+%H:%M:%S')" | tee -a "$LOG"
