#!/usr/bin/env bash
# Run 100 English tasks across all 5 tau2 domains, with per-task logs + token counts.
set -u
cd "$(dirname "$0")"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LOG=scratch_en100.log
: > "$LOG"

run() {
  local domain="$1"; local n="$2"; local save="$3"; shift 3
  echo "=================================================================" | tee -a "$LOG"
  echo ">>> $(date '+%H:%M:%S')  DOMAIN=$domain  N=$n  -> $save" | tee -a "$LOG"
  echo "=================================================================" | tee -a "$LOG"
  uv run tau2 run --domain "$domain" \
    --agent-llm openai/gemma4:31b --user-llm openai/gemma4:31b \
    --num-tasks "$n" --num-trials 1 --max-concurrency 3 \
    --save-to "$save" "$@" 2>&1 | tee -a "$LOG"
  echo "<<< $(date '+%H:%M:%S')  DONE $domain" | tee -a "$LOG"
}

run airline           25 en100_airline
run retail            25 en100_retail
run telecom           25 en100_telecom
run banking_knowledge 15 en100_banking --retrieval-config bm25
run mock              10 en100_mock

echo ">>> generating traces + token CSVs" | tee -a "$LOG"
python make_traces.py en100_airline en100_retail en100_telecom en100_banking en100_mock 2>&1 | tee -a "$LOG"
echo ">>> ALL DONE $(date '+%H:%M:%S')" | tee -a "$LOG"
