#!/usr/bin/env bash
# Set 3 = 2nd trial of set-1's exact 250 (mixed domain), seed 301, saved to s3_*.
#   run_set3.sh en  -> English (levers off) -> s3_en_*
#   run_set3.sh bn  -> Bangla  (levers on)  -> s3_bn_*   (reuses set-1 translations)
set -u; cd "$(dirname "$0")"; export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LANG="${1:?use: run_set3.sh en|bn}"; M="openai/gemma4:31b"; SEED=301
LOG="scratch_s3_${LANG}.log"; : > "$LOG"
run() { # domain taskfile N save [extra...]   taskfile "-" = run current tasks.json (EN first-100)
  local d="$1" tf="$2" n="$3" sv="$4"; shift 4
  local src="data/tau2/domains/$d/tasks.json" bak="data/tau2/domains/$d/tasks.s3.bak"
  if [ "$tf" != "-" ]; then cp "$src" "$bak"; cp "data/tau2/domains/$d/$tf" "$src"; fi
  echo ">>> $(date +%H:%M:%S) S3/$LANG $d N=$n seed=$SEED -> $sv" | tee -a "$LOG"
  uv run tau2 run --domain "$d" --agent-llm "$M" --user-llm "$M" \
     --num-tasks "$n" --num-trials 1 --max-concurrency 2 --seed "$SEED" --auto-resume --save-to "$sv" "$@" 2>&1 | tee -a "$LOG"
  if [ "$tf" != "-" ]; then cp "$bak" "$src"; rm -f "$bak"; fi
  echo "<<< $(date +%H:%M:%S) done $d" | tee -a "$LOG"
}
if [ "$LANG" = "bn" ]; then python bn_levers.py on 2>&1 | tee -a "$LOG"; F100="tasks_bn.json"; FINC="tasks_inc_bn.json"; FADD="tasks_add_bn.json"
else F100="-"; FINC="tasks_inc.json"; FADD="tasks_add.json"; fi
P="s3_${LANG}"
run airline           "$F100" 25 ${P}100_airline
run retail            "$F100" 25 ${P}100_retail
run telecom           "$F100" 25 ${P}100_telecom
run banking_knowledge "$F100" 15 ${P}100_banking --retrieval-config bm25
run mock              "$F100" 10 ${P}100_mock
run airline           "$FINC" 25 ${P}_inc_airline
run retail            "$FINC" 40 ${P}_inc_retail
run telecom           "$FINC" 45 ${P}_inc_telecom
run banking_knowledge "$FINC" 40 ${P}_inc_banking --retrieval-config bm25
run telecom           "$FADD" 24 ${P}_add_telecom
if [ "$LANG" = "bn" ]; then python bn_levers.py off 2>&1 | tee -a "$LOG"; fi
python make_traces.py ${P}100_airline ${P}100_retail ${P}100_telecom ${P}100_banking ${P}100_mock \
  ${P}_inc_airline ${P}_inc_retail ${P}_inc_telecom ${P}_inc_banking ${P}_add_telecom 2>&1 | grep -viE "isn't mapped" | tee -a "$LOG"
echo ">>> S3 $LANG DONE $(date +%H:%M:%S)" | tee -a "$LOG"
