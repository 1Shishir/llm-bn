#!/bin/bash
# Verifies the harness can do everything an evaluation run needs.
# Run inside the harness container:  tac-smoke-test

pass=0; fail=0
ok()   { echo "  [PASS] $1"; pass=$((pass+1)); }
bad()  { echo "  [FAIL] $1"; fail=$((fail+1)); }
check() { local name="$1"; shift; if "$@" >/dev/null 2>&1; then ok "$name"; else bad "$name"; fi; }

echo "== Tooling"
check "docker daemon reachable via socket" docker info
check "docker buildx available"            docker buildx version
check "openhands-ai importable"            python -c "import openhands.core.main"
check "poetry available"                   poetry --version

echo "== Shared trajectory dir ($TAC_SHARED_DIR)"
if [ -d "$TAC_SHARED_DIR" ]; then
    marker="smoke-$$-$RANDOM"
    echo "$marker" > "$TAC_SHARED_DIR/$marker"
    seen=$(docker run --rm -v "$TAC_SHARED_DIR:/x" busybox:1.37.0 cat "/x/$marker" 2>/dev/null)
    rm -f "$TAC_SHARED_DIR/$marker"
    if [ "$seen" = "$marker" ]; then ok "sibling containers see the same dir"; else bad "sibling containers do NOT see $TAC_SHARED_DIR (trajectories would be lost)"; fi
else
    bad "$TAC_SHARED_DIR not mounted"
fi

echo "== Servers (via host network)"
if curl -s -o /dev/null --max-time 5 http://localhost:2999; then
    ok "api-server on localhost:2999"
    # Slim stack for tasks 76, 114, 127, 129, 154, 167, 169: GitLab + RocketChat.
    # ownCloud and Plane are checked only when those containers exist.
    services="rocketchat gitlab"
    names=$(docker ps -a --format '{{.Names}}' 2>/dev/null || true)
    echo "$names" | grep -q owncloud && services="$services owncloud"
    echo "$names" | grep -q plane && services="$services plane"
    for svc in $services; do
        code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 60 "http://localhost:2999/api/healthcheck/$svc")
        if [ "$code" = "200" ]; then ok "$svc healthy"; else bad "$svc not healthy (HTTP $code)"; fi
    done
else
    bad "api-server not reachable on localhost:2999 (run scripts\\start-servers.ps1 first)"
fi

echo "== Task container networking"
img=ghcr.io/theagentcompany/example-image:1.0.0
if docker image inspect "$img" >/dev/null 2>&1; then
    code=$(docker run --rm --network host "$img" \
        curl -s -o /dev/null -w "%{http_code}" --max-time 10 http://localhost:2999/api/healthcheck/gitlab 2>/dev/null)
    if [ "$code" = "200" ]; then ok "task container reaches services on localhost"; else bad "task container cannot reach services (HTTP ${code:-none})"; fi
else
    echo "  [SKIP] $img not pulled"
fi

echo "== LLM config"
if [ -f /tac/evaluation/config.toml ]; then
    if grep -q "REPLACE_ME" /tac/evaluation/config.toml; then bad "config.toml still has REPLACE_ME placeholders"; else ok "config.toml present"; fi
else
    bad "config.toml missing (copy tac-docker/config.toml.example to TheAgentCompany/evaluation/config.toml)"
fi

echo
echo "Result: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
