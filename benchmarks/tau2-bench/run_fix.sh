#!/usr/bin/env bash
set -u; cd "$(dirname "$0")"; export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LOG=scratch_fix.log; : > "$LOG"
cnt(){ python -c "import json,sys;print(len(json.load(open(sys.argv[1],encoding='utf-8'))))" "$1" 2>/dev/null || echo 0; }
fix(){ local dom="$1" save="$2"; shift 2
  local src="data/tau2/domains/$dom/tasks.json" fx="data/tau2/domains/$dom/tasks_fix.json" bak="data/tau2/domains/$dom/tasks.fixbak"
  [ -f "$fx" ] || { echo "skip $dom (no fix file)"|tee -a "$LOG"; return; }
  local n; n=$(cnt "$fx"); [ "$n" -gt 0 ] || { echo "skip $dom (0 tasks)"|tee -a "$LOG"; return; }
  cp "$src" "$bak"; cp "$fx" "$src"
  echo ">>> $(date '+%H:%M:%S') FIX $dom N=$n -> $save"|tee -a "$LOG"
  uv run tau2 run --domain "$dom" --agent-llm openai/gemma4:31b --user-llm openai/gemma4:31b \
    --num-tasks "$n" --num-trials 1 --max-concurrency 2 --save-to "$save" "$@" 2>&1|tee -a "$LOG"
  cp "$bak" "$src"; rm -f "$bak"
  echo "<<< $(date '+%H:%M:%S') DONE $dom"|tee -a "$LOG"
}
fix airline           en_fix_airline
fix retail            en_fix_retail
fix telecom           en_fix_telecom
fix banking_knowledge en_fix_banking --retrieval-config bm25
echo ">>> FIX ALL DONE $(date '+%H:%M:%S')"|tee -a "$LOG"
