#!/usr/bin/env bash
# Run the paired 250-task checkpoint on gpt-oss:20b (Ollama).
#   run_oss.sh en   -> English  (no levers), saves oss_en100_* / oss_en_inc_* / oss_en_add_telecom
#   run_oss.sh bn   -> Bangla   (3 levers on), saves oss_bn100_* / oss_bn_inc_* / oss_bn_add_telecom
# Same task IDs/files as the gemma runs, so results pair directly.
set -u
cd "$(dirname "$0")"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LANG="${1:?use: run_oss.sh en|bn}"
MODEL="openai/gpt-oss:20b"
LOG="scratch_oss_${LANG}.log"; : > "$LOG"

# run_set DOMAIN TASKFILE N SAVE [extra args]
# TASKFILE "-" means run on the current (English original) tasks.json without swapping.
run_set() {
  local domain="$1"; local taskfile="$2"; local n="$3"; local save="$4"; shift 4
  local src="data/tau2/domains/$domain/tasks.json"
  local bak="data/tau2/domains/$domain/tasks.ossrun.bak"
  if [ "$taskfile" != "-" ]; then
    local tf="data/tau2/domains/$domain/$taskfile"
    if [ ! -f "$tf" ]; then echo "!! missing $tf" | tee -a "$LOG"; return; fi
    cp "$src" "$bak"; cp "$tf" "$src"
  fi
  echo "=================================================================" | tee -a "$LOG"
  echo ">>> $(date '+%H:%M:%S')  OSS/$LANG $domain file=$taskfile N=$n -> $save" | tee -a "$LOG"
  uv run tau2 run --domain "$domain" \
    --agent-llm "$MODEL" --user-llm "$MODEL" \
    --num-tasks "$n" --num-trials 1 --max-concurrency 2 \
    --save-to "$save" "$@" 2>&1 | tee -a "$LOG"
  if [ "$taskfile" != "-" ]; then cp "$bak" "$src"; rm -f "$bak"; fi
  echo "<<< $(date '+%H:%M:%S')  DONE $domain" | tee -a "$LOG"
}

if [ "$LANG" = "bn" ]; then
  python bn_levers.py on 2>&1 | tee -a "$LOG"
  F100(){ echo "tasks_bn.json"; }; FINC(){ echo "tasks_inc_bn.json"; }; FADD(){ echo "tasks_add_bn.json"; }
else
  F100(){ echo "-"; }; FINC(){ echo "tasks_inc.json"; }; FADD(){ echo "tasks_add.json"; }
fi
P="oss_${LANG}"

# ---- first-100 slice ----
run_set airline           "$(F100)" 25 ${P}100_airline
run_set retail            "$(F100)" 25 ${P}100_retail
run_set telecom           "$(F100)" 25 ${P}100_telecom
run_set banking_knowledge "$(F100)" 15 ${P}100_banking --retrieval-config bm25
run_set mock              "$(F100)" 10 ${P}100_mock
# ---- +150 incremental ----
run_set airline           "$(FINC)" 25 ${P}_inc_airline
run_set retail            "$(FINC)" 40 ${P}_inc_retail
run_set telecom           "$(FINC)" 45 ${P}_inc_telecom
run_set banking_knowledge "$(FINC)" 40 ${P}_inc_banking --retrieval-config bm25
# ---- +24 telecom add ----
run_set telecom           "$(FADD)" 24 ${P}_add_telecom

if [ "$LANG" = "bn" ]; then python bn_levers.py off 2>&1 | tee -a "$LOG"; fi

echo ">>> traces" | tee -a "$LOG"
python make_traces.py ${P}100_airline ${P}100_retail ${P}100_telecom ${P}100_banking ${P}100_mock \
  ${P}_inc_airline ${P}_inc_retail ${P}_inc_telecom ${P}_inc_banking ${P}_add_telecom 2>&1 | grep -viE "isn't mapped" | tee -a "$LOG"
echo ">>> OSS $LANG ALL DONE $(date '+%H:%M:%S')" | tee -a "$LOG"
