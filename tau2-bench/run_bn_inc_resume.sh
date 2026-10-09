#!/usr/bin/env bash
# Resume the BN inc run: banking (40, skips the 2 already done) + telecom add (24).
# airline/retail/telecom inc already complete. Levers on -> run -> levers off -> traces.
set -u
cd "$(dirname "$0")"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LOG=scratch_bn_inc.log

run_set() {
  local domain="$1"; local taskfile="$2"; local n="$3"; local save="$4"; shift 4
  local src="data/tau2/domains/$domain/tasks.json"
  local tf="data/tau2/domains/$domain/$taskfile"
  local bak="data/tau2/domains/$domain/tasks.enrun.bak"
  cp "$src" "$bak"; cp "$tf" "$src"
  echo "=================================================================" | tee -a "$LOG"
  echo ">>> $(date '+%H:%M:%S')  BN RESUME $domain file=$taskfile N=$n -> $save" | tee -a "$LOG"
  uv run tau2 run --domain "$domain" \
    --agent-llm openai/gemma4:31b --user-llm openai/gemma4:31b \
    --num-tasks "$n" --num-trials 1 --max-concurrency 2 \
    --save-to "$save" "$@" 2>&1 | tee -a "$LOG"
  cp "$bak" "$src"; rm -f "$bak"
  echo "<<< $(date '+%H:%M:%S')  DONE $domain (English tasks.json restored)" | tee -a "$LOG"
}

echo ">>> ensure Bangla levers on" | tee -a "$LOG"
python bn_levers.py on 2>&1 | tee -a "$LOG"

run_set banking_knowledge tasks_inc_bn.json 40 bn_inc_banking --retrieval-config bm25
run_set telecom           tasks_add_bn.json 24 bn_add_telecom

echo ">>> restoring English levers" | tee -a "$LOG"
python bn_levers.py off 2>&1 | tee -a "$LOG"

echo ">>> generating BN inc traces + token CSVs" | tee -a "$LOG"
python make_traces.py bn_inc_airline bn_inc_retail bn_inc_telecom bn_inc_banking bn_add_telecom 2>&1 | tee -a "$LOG"
echo ">>> BN INC RESUME DONE $(date '+%H:%M:%S')" | tee -a "$LOG"
