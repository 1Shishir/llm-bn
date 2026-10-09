#!/usr/bin/env bash
# Run the +150 incremental ENGLISH tasks (no overlap with the first 100).
# Per domain: back up tasks.json, swap in tasks_inc.json, run, restore.
set -u
cd "$(dirname "$0")"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LOG=scratch_en_inc.log
: > "$LOG"

run_dom() {
  local domain="$1"; local n="$2"; local save="$3"; shift 3
  local src="data/tau2/domains/$domain/tasks.json"
  local inc="data/tau2/domains/$domain/tasks_inc.json"
  local bak="data/tau2/domains/$domain/tasks.enrun.bak"
  if [ ! -f "$inc" ]; then echo "!! no $inc, skip $domain" | tee -a "$LOG"; return; fi
  cp "$src" "$bak"; cp "$inc" "$src"
  echo "=================================================================" | tee -a "$LOG"
  echo ">>> $(date '+%H:%M:%S')  EN-INC DOMAIN=$domain  N=$n  -> $save" | tee -a "$LOG"
  echo "=================================================================" | tee -a "$LOG"
  uv run tau2 run --domain "$domain" \
    --agent-llm openai/gemma4:31b --user-llm openai/gemma4:31b \
    --num-tasks "$n" --num-trials 1 --max-concurrency 2 \
    --save-to "$save" "$@" 2>&1 | tee -a "$LOG"
  cp "$bak" "$src"; rm -f "$bak"
  echo "<<< $(date '+%H:%M:%S')  DONE $domain (English tasks.json restored)" | tee -a "$LOG"
}

run_dom airline           25 en_inc_airline
run_dom retail            40 en_inc_retail
run_dom telecom           45 en_inc_telecom
run_dom banking_knowledge 40 en_inc_banking --retrieval-config bm25

echo ">>> generating traces + token CSVs" | tee -a "$LOG"
python make_traces.py en_inc_airline en_inc_retail en_inc_telecom en_inc_banking 2>&1 | tee -a "$LOG"
echo ">>> EN-INC ALL DONE $(date '+%H:%M:%S')" | tee -a "$LOG"
