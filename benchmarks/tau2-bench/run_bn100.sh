#!/usr/bin/env bash
# Run the 100 full-Bangla tasks. For each domain: back up English tasks.json,
# swap in tasks_bn.json, run (save to bn100_<domain>), then ALWAYS restore English.
set -u
cd "$(dirname "$0")"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LOG=scratch_bn100.log
: > "$LOG"

run_dom() {
  local domain="$1"; local n="$2"; local save="$3"; shift 3
  local src="data/tau2/domains/$domain/tasks.json"
  local bn="data/tau2/domains/$domain/tasks_bn.json"
  local bak="data/tau2/domains/$domain/tasks.enrun.bak"
  if [ ! -f "$bn" ]; then echo "!! no $bn, skipping $domain" | tee -a "$LOG"; return; fi
  cp "$src" "$bak"
  cp "$bn" "$src"
  echo "=================================================================" | tee -a "$LOG"
  echo ">>> $(date '+%H:%M:%S')  BN DOMAIN=$domain  N=$n  -> $save" | tee -a "$LOG"
  echo "=================================================================" | tee -a "$LOG"
  uv run tau2 run --domain "$domain" \
    --agent-llm openai/gemma4:31b --user-llm openai/gemma4:31b \
    --num-tasks "$n" --num-trials 1 --max-concurrency 3 \
    --save-to "$save" "$@" 2>&1 | tee -a "$LOG"
  cp "$bak" "$src"   # restore English
  rm -f "$bak"
  echo "<<< $(date '+%H:%M:%S')  DONE $domain (English tasks.json restored)" | tee -a "$LOG"
}

DOM="${1:-all}"
if [ "$DOM" = "all" ]; then
  run_dom airline           25 bn100_airline
  run_dom retail            25 bn100_retail
  run_dom telecom           25 bn100_telecom
  run_dom banking_knowledge 15 bn100_banking --retrieval-config bm25
  run_dom mock              10 bn100_mock
else
  # run a single domain for smoke-testing: run_bn100.sh mock 2 bn_smoke_mock
  run_dom "$1" "$2" "$3" "${@:4}"
fi

echo ">>> generating BN traces + token CSVs" | tee -a "$LOG"
python make_traces.py bn100_airline bn100_retail bn100_telecom bn100_banking bn100_mock 2>&1 | tee -a "$LOG"
echo ">>> BN ALL DONE $(date '+%H:%M:%S')" | tee -a "$LOG"
