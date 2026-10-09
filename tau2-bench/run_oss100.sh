#!/usr/bin/env bash
# gpt-oss:20b on the matched FIRST-100 subset only (airline25,retail25,telecom25,banking15,mock10).
#   run_oss100.sh en  -> English (no levers) -> oss_en100_*
#   run_oss100.sh bn  -> Bangla  (levers on) -> oss_bn100_*
set -u
cd "$(dirname "$0")"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LANG="${1:?use: run_oss100.sh en|bn}"
MODEL="openai/gpt-oss:20b"
LOG="scratch_oss100_${LANG}.log"; : > "$LOG"

run_set() {
  local domain="$1"; local taskfile="$2"; local n="$3"; local save="$4"; shift 4
  local src="data/tau2/domains/$domain/tasks.json"
  local bak="data/tau2/domains/$domain/tasks.ossrun.bak"
  if [ "$taskfile" != "-" ]; then cp "$src" "$bak"; cp "data/tau2/domains/$domain/$taskfile" "$src"; fi
  echo ">>> $(date '+%H:%M:%S')  OSS100/$LANG $domain N=$n -> $save" | tee -a "$LOG"
  uv run tau2 run --domain "$domain" --agent-llm "$MODEL" --user-llm "$MODEL" \
    --num-tasks "$n" --num-trials 1 --max-concurrency 2 --save-to "$save" "$@" 2>&1 | tee -a "$LOG"
  if [ "$taskfile" != "-" ]; then cp "$bak" "$src"; rm -f "$bak"; fi
  echo "<<< $(date '+%H:%M:%S') DONE $domain" | tee -a "$LOG"
}

if [ "$LANG" = "bn" ]; then python bn_levers.py on 2>&1 | tee -a "$LOG"; T100="tasks_bn.json"; else T100="-"; fi
P="oss_${LANG}100"
run_set airline           "$T100" 25 ${P}_airline
run_set retail            "$T100" 25 ${P}_retail
run_set telecom           "$T100" 25 ${P}_telecom
run_set banking_knowledge "$T100" 15 ${P}_banking --retrieval-config bm25
run_set mock              "$T100" 10 ${P}_mock
if [ "$LANG" = "bn" ]; then python bn_levers.py off 2>&1 | tee -a "$LOG"; fi
echo ">>> traces" | tee -a "$LOG"
python make_traces.py ${P}_airline ${P}_retail ${P}_telecom ${P}_banking ${P}_mock 2>&1 | grep -viE "isn't mapped" | tee -a "$LOG"
echo ">>> OSS100 $LANG DONE $(date '+%H:%M:%S')" | tee -a "$LOG"
