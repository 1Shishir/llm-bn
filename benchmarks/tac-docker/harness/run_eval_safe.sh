#!/bin/bash
# Same flow as TheAgentCompany/evaluation/run_eval.sh, adapted for the harness container:
#   * never runs `docker system prune` / `docker volume prune` (those would wipe
#     unrelated containers and volumes on a shared Docker Desktop)
#   * cleans up only the task image, OpenHands runtime images and runtime containers
#   * --task lets you run a subset of tasks
#   * runs tac-preflight before every task (services reset + checked against the golden
#     baseline, then a no-agent rehearsal of the real run path); a task that fails
#     preflight is not run, and is logged as blocked. --quick-preflight skips reset + rehearsal
#
# Usage:
#   tac-run-eval --agent-llm-config agent --env-llm-config env [--task NAME]... \
#                [--outputs-path outputs] [--server-hostname localhost] [--version 1.0.0] \
#                [--run-npc-tasks-only] [--keep-images] [--quick-preflight] [--no-preflight]

EVAL_DIR=/tac/evaluation
TASKS_DIR=/tac/workspaces/tasks

AGENT_LLM_CONFIG="agent"
ENV_LLM_CONFIG="env"
OUTPUTS_PATH="outputs"
# not "localhost": in Docker Desktop it resolves to IPv6 ::1, and init.sh's ping/awk parsing
# then writes a non-IP into /etc/hosts, sending the-agent-company.com to the public internet
SERVER_HOSTNAME="127.0.0.1"
VERSION="1.0.0"
RUN_NPC_TASKS_ONLY=false
KEEP_IMAGES=false
PREFLIGHT=true
PREFLIGHT_RESET=true
TASKS=()
LANG_OPT="en"
INSTRUCTION_DIR=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --agent-llm-config) AGENT_LLM_CONFIG="$2"; shift 2 ;;
        --env-llm-config)   ENV_LLM_CONFIG="$2"; shift 2 ;;
        --outputs-path)     OUTPUTS_PATH="$2"; shift 2 ;;
        --server-hostname)  SERVER_HOSTNAME="$2"; shift 2 ;;
        --version)          VERSION="$2"; shift 2 ;;
        --task)             TASKS+=("${2%-image}"); shift 2 ;;
        --run-npc-tasks-only) RUN_NPC_TASKS_ONLY=true; shift ;;
        --keep-images)      KEEP_IMAGES=true; shift ;;
        --quick-preflight)  PREFLIGHT_RESET=false; shift ;;
        --no-preflight)     PREFLIGHT=false; shift ;;
        --lang)             LANG_OPT="$2"; shift 2 ;;
        --instruction-dir)  INSTRUCTION_DIR="$2"; shift 2 ;;
        -h|--help)          sed -n '2,14p' "$0"; exit 0 ;;
        *) echo "Unknown argument: $1"; exit 1 ;;
    esac
done

cd "$EVAL_DIR" || { echo "Repo not mounted at /tac"; exit 1; }

if [ ! -f config.toml ]; then
    echo "Error: $EVAL_DIR/config.toml not found."
    echo "Copy tac-docker/config.toml.example to TheAgentCompany/evaluation/config.toml and fill in your keys."
    exit 1
fi

if [ ! -d "$TAC_SHARED_DIR" ]; then
    echo "Error: shared dir $TAC_SHARED_DIR is not mounted (start the harness with docker compose)."
    exit 1
fi
export TMPDIR="$TAC_SHARED_DIR"

if [[ ! "$OUTPUTS_PATH" = /* ]]; then
    OUTPUTS_PATH="$EVAL_DIR/$OUTPUTS_PATH"
fi
mkdir -p "$OUTPUTS_PATH"

if [ ${#TASKS[@]} -eq 0 ]; then
    for task_dir in "$TASKS_DIR"/*/; do
        TASKS+=("$(basename "$task_dir")")
    done
fi

echo "Agent LLM config:   $AGENT_LLM_CONFIG"
echo "Env LLM config:     $ENV_LLM_CONFIG"
echo "Outputs path:       $OUTPUTS_PATH"
echo "Server hostname:    $SERVER_HOSTNAME"
echo "Tasks selected:     ${#TASKS[@]}"
echo "NPC tasks only:     $RUN_NPC_TASKS_ONLY"

# /tmp/tac-shared is mounted as /outputs inside the agent's sandbox: it must hold nothing
# from an earlier task or language (screenshots, editor history, downloaded files)
wipe_shared() {
    find "$TAC_SHARED_DIR" -mindepth 1 -delete 2>/dev/null
}

cleanup_runtime() {
    docker ps -aq --filter "name=openhands-runtime" | xargs -r docker rm -f >/dev/null 2>&1
    if [ "$KEEP_IMAGES" = false ]; then
        docker image rm "$1" >/dev/null 2>&1
        docker images "ghcr.io/all-hands-ai/runtime" -q | xargs -r docker rmi -f >/dev/null 2>&1
    fi
}

wipe_shared
for task_name in "${TASKS[@]}"; do
    task_dir="$TASKS_DIR/$task_name"
    if [ ! -d "$task_dir" ]; then
        echo "Skipping $task_name - no such task in $TASKS_DIR"
        continue
    fi
    if [ -f "$OUTPUTS_PATH/eval_${task_name}-image.json" ]; then
        echo "Skipping $task_name - evaluation file already exists"
        continue
    fi
    if [ "$RUN_NPC_TASKS_ONLY" = true ] && [ ! -f "$task_dir/scenarios.json" ]; then
        echo "Skipping $task_name - no scenarios.json (npc-only mode)"
        continue
    fi

    task_image="ghcr.io/theagentcompany/${task_name}-image:${VERSION}"
    echo "=================================================================="
    echo "Running $task_name ($task_image)"
    echo "=================================================================="

    if [ "$PREFLIGHT" = true ]; then
        report="$OUTPUTS_PATH/preflight/${task_name}_$(date -u +%Y%m%dT%H%M%SZ).json"
        reset_flag=(); [ "$PREFLIGHT_RESET" = true ] && reset_flag=(--reset --rehearse)
        if ! tac-preflight --task "$task_name" --version "$VERSION" "${reset_flag[@]}" \
                --server-hostname "$SERVER_HOSTNAME" \
                --agent-llm-config "$AGENT_LLM_CONFIG" --env-llm-config "$ENV_LLM_CONFIG" \
                --outputs-path "$OUTPUTS_PATH" --json-out "$report"; then
            labels=$(jq -r '.failed_labels | join(",")' "$report" 2>/dev/null)
            printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$task_name" "$labels" "$report" \
                >> "$OUTPUTS_PATH/preflight_blocked.tsv"
            echo "BLOCKED $task_name: environment not verified [$labels], task not run (see $report)"
            continue
        fi
    fi

    # A runtime image build can hang on a stalled download (idle CPU, no error). Give each
    # attempt a time limit and retry, so one network stall cannot block the whole run.
    for attempt in 1 2 3; do
        timeout -k 30 "${TASK_TIMEOUT:-2400}" poetry run python run_eval.py             --agent-llm-config "$AGENT_LLM_CONFIG"             --env-llm-config "$ENV_LLM_CONFIG"             --outputs-path "$OUTPUTS_PATH"             --server-hostname "$SERVER_HOSTNAME"             --task-image-name "$task_image"             --lang "$LANG_OPT"             ${INSTRUCTION_DIR:+--instruction-dir "$INSTRUCTION_DIR"}
        [ -f "$OUTPUTS_PATH/eval_${task_name}-image.json" ] && break
        echo "attempt $attempt for $task_name produced no result (timeout or error); cleaning up and retrying"
        pkill -f "buildx build" 2>/dev/null
        docker ps -aq --filter "name=openhands-runtime" | xargs -r docker rm -f >/dev/null 2>&1
        wipe_shared
        sleep 5
    done

    # Render a readable per-task trace (think -> act -> result for every step) next to the
    # trajectory, so a failure can be diagnosed without parsing the raw JSON.
    if [ -f "$OUTPUTS_PATH/traj_${task_name}-image.json" ]; then
        python /opt/tac-docker/harness/traj_to_trace.py \
            "$OUTPUTS_PATH/traj_${task_name}-image.json" \
            "$OUTPUTS_PATH/trace_${task_name}-image.txt" 2>/dev/null \
            && echo "trace written: trace_${task_name}-image.txt"
    fi

    cleanup_runtime "$task_image"
    wipe_shared
done

echo "Evaluation run finished. Summarise with:"
echo "  poetry run python summarise_results.py $OUTPUTS_PATH"
