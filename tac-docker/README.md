# TheAgentCompany on Windows + Docker Desktop

Run-ready setup for [TheAgentCompany](../TheAgentCompany) benchmark. Everything runs in
Docker; nothing else needs installing on Windows. The upstream repo is left untouched.

```
tac-docker/
├── scripts/
│   ├── pull-images.ps1    # pull GitLab + RocketChat images ( -Full adds ownCloud and Plane)
│   ├── start-servers.ps1  # launch GitLab + RocketChat, wait until healthy ( -Full adds the rest)
│   ├── status.ps1         # container + health overview
│   └── stop-servers.ps1   # remove the benchmark's server containers
├── harness/               # evaluation container: Python 3.12, Poetry, OpenHands 0.42, Docker CLI
├── minio/                 # drop-in replacement for the deleted minio/minio image
├── docker-compose.yml     # runs the harness container
└── config.toml.example    # LLM config template
```

## How it fits together

```
Windows ── docker CLI ──► Docker Desktop VM (shared "host" network)
                           ├─ api-server :2999  ── starts/resets ──► gitlab :8929, rocketchat :3000, redis
                           ├─ tac-harness (OpenHands) ── creates ──► task runtime container
                           └─ task runtime  ── the-agent-company.com → 127.0.0.1 ──► services
```

## One-time machine setup (already done)

- Docker Desktop 4.44 (WSL2 backend) with Compose v2
- `%USERPROFILE%\.wslconfig` sets `memory=20GB` for the Docker VM (default was ~16 GB)
- Optional: Docker Desktop, then **Settings > Resources > Network > Enable host networking**.
  It isn't needed to run the benchmark. It only lets you reach port 2999 and the agent
  runtime's ports from Windows.

## Run it

All commands run from PowerShell in this `tac-docker` folder.

**1. Pull images** (once; re-runnable):
```powershell
powershell -ExecutionPolicy Bypass -File scripts\pull-images.ps1
```

**2. Start the servers** (GitLab’s first boot is the slow part, often 10–20 min):
```powershell
powershell -ExecutionPolicy Bypass -File scripts\start-servers.ps1
```
Default scope is the seven tasks `76`, `114`, `127`, `129`, `154`, `167`, `169`. Their
`dependencies.yml` files list only GitLab and RocketChat, so ownCloud and Plane stay off.
Pass `-Full` to `pull-images.ps1` and `start-servers.ps1` to bring the other two up as well.

Services from your Windows browser (logins in `TheAgentCompany/servers/README.md`):
GitLab http://localhost:8929 · RocketChat http://localhost:3000.

**3. Add your LLM keys** to `TheAgentCompany/evaluation/config.toml` (already created from
`config.toml.example`; git-ignored):
- `[llm.agent]`: the model being benchmarked
- `[llm.env]`: the model used for NPC coworkers and LLM-based grading. It should be at least
  claude-3.5-sonnet class.

**4. Start the harness and verify:**
```powershell
docker compose up -d --build
docker exec -it tac-harness tac-smoke-test
```

**5. Run tasks.** `tac-run-eval` runs `tac-preflight` before every task (see below). A task
that fails preflight is **not run** and is logged in `outputs/preflight_blocked.tsv`.
```powershell
# one task (no service dependencies, so it's a fast first run)
docker exec -it tac-harness tac-run-eval --agent-llm-config agent --env-llm-config env --task ds-sql-exercise

# preflight without resetting services first (faster, weaker proof), or no preflight at all
docker exec -it tac-harness tac-run-eval --task ds-sql-exercise --quick-preflight
docker exec -it tac-harness tac-run-eval --task ds-sql-exercise --no-preflight

# a few tasks
docker exec -it tac-harness tac-run-eval --task admin-make-spreadsheet --task hr-salary-analysis

# everything (175 tasks, takes days; resumable: finished tasks are skipped)
docker exec -it tac-harness tac-run-eval

# only the 41 tasks with NPC coworkers
docker exec -it tac-harness tac-run-eval --run-npc-tasks-only
```
Results land in `TheAgentCompany/evaluation/outputs/` (`eval_*.json`, `traj_*.json`,
screenshots). Summarise with:
```powershell
docker exec -it tac-harness poetry run python summarise_results.py /tac/evaluation/outputs
```
Task list: `TheAgentCompany/workspaces/README.md`. Each task runs OpenHands with a
$4 budget and 100-iteration cap (set in `evaluation/run_eval.py`).

**Stop everything:**
```powershell
powershell -ExecutionPolicy Bypass -File scripts\stop-servers.ps1
docker compose down
```

## Preflight: proving a failure is not the environment

`tac-preflight` checks everything a run depends on and gives each failure a label naming the
non-agent cause, so a blocked run is never counted as an agent failure. It writes a JSON
report (all checks, versions, image digests, state fingerprints) to
`TheAgentCompany/evaluation/outputs/preflight/`: keep it next to the run as evidence.

```powershell
docker exec -it tac-harness tac-preflight --task admin-make-spreadsheet           # scope from dependencies.yml
docker exec -it tac-harness tac-preflight --task admin-make-spreadsheet --reset   # + reset and verify baseline
docker exec -it tac-harness tac-preflight --rocketchat --owncloud --no-llm        # pick services by hand
docker exec -it tac-harness tac-preflight --all                                   # all four services
docker exec -it tac-harness tac-preflight --task X --instruction /tac/path/task.bn.md --lang bn
```
Exit code 0 = verified (warnings allowed), 1 = blocked.

| Group | Checks | Failure label |
|---|---|---|
| Machine and Docker | Docker socket, buildx, Linux harness (OpenHands drops the browser on Windows), versions, free RAM and disk | `ENV-HOST` |
| Network | service ports; `the-agent-company.com` mapped the way `init.sh` does it inside the task container; GitHub (Plane reset) | `ENV-NET` |
| Services | health checks; login with the **graders' own credentials** (GitLab token, ownCloud, Plane key, RocketChat); NPC accounts; Redis | `SERVICE-DOWN`, `SERVICE-AUTH` |
| Clean state | no leftover task or agent containers; no stale results; service state identical to the golden baseline (after `--reset`) | `STATE-LEAK` |
| Task and agent | image digest, files, evaluator decrypts, instruction language and hash, OpenHands tool list includes `browser`, iteration and budget limits | `TASK-SETUP` |
| Models | agent LLM answers; environment LLM answers through the task image's LiteLLM (graders) **and** sotopia's OpenAI-compatible path (NPCs); context window known | `LLM` |
| Rehearsal (`--rehearse`) | the **real run path with no agent**, using `run_eval.py`'s own functions: runtime starts, `init.sh` succeeds, service resets finished when setup returns, NPC processes alive, browser logs in, grader runs on a handed-over trajectory; records the **do-nothing score** | `HARNESS` |

Why the rehearsal exists: every other check tests one part on its own, and the first real run
still failed, because the parts were wired together wrongly (`run_eval.py` never passed the
settings to `init.sh`). The rehearsal exercises the wiring itself. `tac-run-eval` runs
`--reset --rehearse` before every task unless you pass `--quick-preflight`.

The golden baseline (`baseline/golden_state.json`) was recorded on freshly seeded servers with
`tac-preflight --all --save-baseline`. Re-record it only after a fresh `start-servers.ps1`.

## Manual / non-OpenHands mode

To drive a task with your own agent or by hand:
```powershell
docker run --name my-task --network host -it ghcr.io/theagentcompany/admin-make-spreadsheet-image:1.0.0 bash
```
then inside the container:
```bash
echo "" >> /etc/hosts   # init.sh appends without a newline
SERVER_HOSTNAME=127.0.0.1 LITELLM_API_KEY=... LITELLM_BASE_URL=... LITELLM_MODEL=... bash /utils/init.sh
cat /instruction/task.md        # do the task
LITELLM_API_KEY=... LITELLM_BASE_URL=... LITELLM_MODEL=... \
DECRYPTION_KEY='theagentcompany is all you need' \
python_default /utils/eval.py --trajectory_path /path/to/traj --output_path /tmp/result.json
```

## Fixes applied vs. upstream

| Problem upstream | Fix here |
|---|---|
| `bitnami/mongodb:5.0` was deleted from Docker Hub (2025), but the published `servers-api-server:1.0.0` image still references it, so RocketChat never starts | pull `bitnamilegacy/mongodb:5.0` and tag it locally under the old name |
| `minio/minio:RELEASE.2024-11-07T00-52-20Z` was deleted from every registry when MinIO archived its community edition, so Plane never starts | `minio/Dockerfile` wraps `bitnamilegacy/minio:2024.11.7` (same MinIO release) under the old tag |
| `servers/setup.bat` pulls the deleted Mongo image, and its `goto`-in-`for` health loop doesn't work in cmd.exe | `scripts/start-servers.ps1` |
| Windows setup assumed Docker Desktop host networking for health checks | checks run inside the Docker VM via `docker exec` |
| `evaluation/run_eval.sh` runs `docker system prune -f` and `docker volume prune -f` after every task, which deletes **unrelated** stopped containers and volumes | `tac-run-eval` removes only the task image, OpenHands runtime images and `openhands-runtime*` containers |
| OpenHands mounts a host temp dir into the task container; a harness running in a container would lose trajectories | `/tmp/tac-shared` is mounted at the same path in the harness and Docker VM (checked by `tac-smoke-test`) |
| Since upstream commit `b4963b6` (2025-08-10), `run_eval.py` builds `SERVER_HOSTNAME=… LITELLM_…=… echo "" \| sudo tee -a /etc/hosts && bash /utils/init.sh`. A `VAR=value` prefix only applies to `echo`, so **`init.sh` gets no hostname and no LLM settings**: the hostname falls back to `localhost`, and the NPCs it launches have no API key and stay silent | `evaluation/run_eval.py` `init_task_env()` writes the newline first, then puts the variables directly before `init.sh` (`run_eval.py` is the only upstream file changed; see `git diff`). `tac-preflight` checks this with the real command |
| RocketChat and Plane resets run in api-server **background threads**; `init.sh`'s health wait passes before they finish (measured: still running 4 s after `init.sh` returned), so the agent, and the NPCs `init.sh` launches, start on a half-reset environment | `run_eval.py` `init_task_env()` now waits until api-server runs no reset job (`wait_for_service_resets()`); the rehearsal measures it |
| `init.sh` gets the service IP with `ping SERVER_HOSTNAME \| awk -F'[()]'`. With `localhost` this yields the text `localhost` (ping resolves to IPv6 `::1`), so `the-agent-company.com` falls through to the **public internet** and every service call fails | `tac-run-eval` uses `--server-hostname 127.0.0.1` (checked by `tac-preflight`) |

## GitLab graders' token (renewed)

`root-token` (used by every GitLab grader, `workspaces/base_image/config.py`) was baked into the
GitLab image with a 365-day expiry and expired Nov 2025, making the `@grader` silently score 0.
Renewed on 2026-09-30 with the user's approval:

```
docker exec gitlab gitlab-rails runner "PersonalAccessToken.find_by(name: 'root-token').update_columns(expires_at: Date.today + 10.years)"
```
A GitLab reset recreates the container from the image, which restores the expired token, so
`harness/renew_gitlab_token.sh` re-applies the renewal after every reset (called from
`run_eval.py` `wait_for_service_resets()` and from `tac-preflight --reset`). If you reset GitLab
by hand, run that script afterwards.

## Troubleshooting

- **A service never becomes healthy:** `scripts\status.ps1`, then `docker logs api-server`,
  `docker logs gitlab`, etc. Re-running `start-servers.ps1` resets everything from scratch.
- **Plane stuck:** it downloads seed data from GitHub at startup. Containers need access to
  `raw.githubusercontent.com` and `github.com` (verified working on this machine).
- **Out of memory / very slow:** close other containers or raise `memory=` in
  `%USERPROFILE%\.wslconfig`, then `wsl --shutdown` and restart Docker Desktop.
- **After a reboot:** api-server has `--restart always`, so when Docker Desktop starts it
  re-runs the full reset automatically. Wait for `status.ps1` to show all 200s.
- **Disk:** servers take ~30 GB; each task image plus its OpenHands runtime image is a few GB
  and is deleted after the task unless you pass `--keep-images`.
- **Building task images locally:** the checkout uses `core.autocrlf=true`, and CRLF breaks
  shell scripts inside images. Use `git config core.autocrlf input` and re-checkout first.
  Pulling the published images is unaffected.
