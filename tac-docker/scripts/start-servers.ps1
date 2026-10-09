# Starts TheAgentCompany server stack on Docker Desktop (Windows).
# Replaces upstream servers/setup.bat, which references removed images and whose
# health-check loop does not work in cmd.exe.
#
# The api-server container orchestrates the stack. With SKIP_SETUP it does not launch
# services itself; this script then starts only GitLab, RocketChat and the NPC Redis store.
#
# Health checks run inside the Docker VM (docker exec), so this works whether or not
# Docker Desktop's "Enable host networking" is ticked. That setting only matters for
# reaching the api-server (port 2999) from Windows itself.
#
# Default (slim) mode starts only GitLab, RocketChat(+MongoDB) and the NPC Redis store.
# That is the union of dependencies.yml for the tasks being run:
#   76  pm-ask-for-issue-and-create-in-gitlab
#   114 sde-check-high-priority-issue
#   127 sde-create-new-gitlab-project-logo
#   129 sde-create-new-repo
#   154 sde-reply-community-issue-by-asking-npc
#   167 sde-summarize-recent-issues
#   169 sde-troubleshoot-dev-setup
# Each lists gitlab + rocketchat. ownCloud and Plane are not started.
# -Full restores upstream behaviour (also ownCloud + Plane).
param(
    [int]$TimeoutMinutes = 45,
    [switch]$Full
)

$ErrorActionPreference = 'Continue'
$ApiImage = 'ghcr.io/theagentcompany/servers-api-server:1.0.0'

function Fail($msg) { Write-Host "ERROR: $msg" -ForegroundColor Red; exit 1 }

# HTTP status of a URL as seen from the Docker VM's host network (via api-server)
function Get-VmHttpCode($url, $timeout = 5) {
    $c = docker exec api-server curl -s -o /dev/null -w "%{http_code}" --max-time $timeout $url 2>$null
    if ($c) { $c } else { '000' }
}

Write-Host "== Checking Docker"
docker info *> $null
if ($LASTEXITCODE -ne 0) { Fail "Docker daemon is not running. Start Docker Desktop first." }
docker compose version

Write-Host "== Checking images"
# api-server:1.0.0 still references docker.io/bitnami/mongodb:5.0, which Bitnami removed.
docker image inspect bitnamilegacy/mongodb:5.0 *> $null
if ($LASTEXITCODE -ne 0) { docker pull bitnamilegacy/mongodb:5.0 }
docker tag bitnamilegacy/mongodb:5.0 docker.io/bitnami/mongodb:5.0
# Plane's minio/minio image was deleted upstream; build the drop-in replacement.
docker image inspect minio/minio:RELEASE.2024-11-07T00-52-20Z *> $null
if ($Full -and $LASTEXITCODE -ne 0) {
    docker build -q -t minio/minio:RELEASE.2024-11-07T00-52-20Z (Join-Path $PSScriptRoot '..\minio')
    if ($LASTEXITCODE -ne 0) { Fail "Could not build the MinIO replacement image." }
}
docker image inspect $ApiImage *> $null
if ($LASTEXITCODE -ne 0) { Fail "Images missing. Run scripts\pull-images.ps1 first." }

Write-Host "== Starting api-server"
docker rm -f api-server *> $null
# SKIP_SETUP=True stops api-server from running `make start-all` (GitLab + Plane + everything).
$SkipSetup = if ($Full) { 'False' } else { 'True' }
docker run -d `
    --name api-server `
    --network host `
    --restart always `
    -e SKIP_SETUP=$SkipSetup `
    -v /var/run/docker.sock:/var/run/docker.sock `
    $ApiImage
if ($LASTEXITCODE -ne 0) { Fail "Could not start api-server." }
$Services = if ($Full) { 'rocketchat', 'owncloud', 'gitlab', 'plane' } else { 'rocketchat', 'gitlab' }

$deadline = (Get-Date).AddMinutes($TimeoutMinutes)

Write-Host "== Waiting for api-server on port 2999 (first run can take 10-20 min: it resets every service)"
while ($true) {
    $c = Get-VmHttpCode 'http://localhost:2999/'
    if ($c -ne '000') { break }
    if ((Get-Date) -gt $deadline) { Fail "Timed out waiting for api-server. Check: docker logs api-server" }
    $running = (docker ps --format "{{.Names}}" | Measure-Object -Line).Lines
    Write-Host ("  {0:HH:mm:ss} still starting... ({1} containers running)" -f (Get-Date), $running)
    Start-Sleep -Seconds 20
}
Write-Host "api-server is up"

if (-not $Full) {
    # Stop services these tasks do not use, if an earlier run left them up.
    docker stop owncloud owncloud-collabora 2>$null | Out-Null
    $planeIds = docker ps -q --filter "label=com.docker.compose.project=plane-app"
    if ($planeIds) { docker stop $planeIds | Out-Null }

    # Same steps as `make start-all`, limited to GitLab, RocketChat and the NPC Redis store.
    Write-Host "== Starting GitLab, RocketChat, NPC Redis (slim mode)"
    docker exec api-server make -C /workspace reset-gitlab
    docker exec api-server sh -c 'cd /workspace && docker compose -p theagentcompany up -d mongodb rocketchat'
    docker exec api-server make -C /workspace reset-sotopia-redis
    docker exec api-server make -C /workspace reset-rocketchat
}

Write-Host "== Health checks"
foreach ($svc in $Services) {
    while ($true) {
        $c = Get-VmHttpCode "http://localhost:2999/api/healthcheck/$svc" 60
        if ($c -eq '200') { Write-Host "  $svc is ready" -ForegroundColor Green; break }
        if ((Get-Date) -gt $deadline) { Fail "Timed out waiting for $svc (last HTTP $c). See docs/SETUP.md troubleshooting." }
        Write-Host ("  {0:HH:mm:ss} waiting for {1} (HTTP {2})" -f (Get-Date), $svc, $c)
        Start-Sleep -Seconds 15
    }
}

Write-Host ""
Write-Host "All services are up and running!" -ForegroundColor Green
Write-Host "  GitLab     http://localhost:8929   root / theagentcompany"
if ($Full) { Write-Host "  ownCloud   http://localhost:8092   theagentcompany / theagentcompany" }
if ($Full) { Write-Host "  Plane      http://localhost:8091   agent@company.com / theagentcompany" }
Write-Host "  RocketChat http://localhost:3000   theagentcompany / theagentcompany"
