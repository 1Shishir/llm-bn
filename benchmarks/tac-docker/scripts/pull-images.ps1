# Pulls the Docker images for the services the selected tasks need.
# Default is GitLab + RocketChat + NPC Redis (tasks 76, 114, 127, 129, 154, 167, 169).
# -Full also pulls ownCloud, Plane and their dependencies (~30 GB total).
# Safe to re-run: already-pulled images are skipped quickly by Docker.
param(
    [int]$Retries = 5,
    [switch]$Full
)

$ErrorActionPreference = 'Continue'

$images = @(
    'ghcr.io/theagentcompany/servers-api-server:1.0.0',
    'ghcr.io/theagentcompany/servers-rocketchat-npc-data-population:1.0.0',
    'redis/redis-stack-server:7.4.0-v0',
    'bitnamilegacy/mongodb:5.0',
    'registry.rocket.chat/rocketchat/rocket.chat:5.3.0',
    # GitLab is by far the largest image, so pull it last
    'ghcr.io/theagentcompany/servers-gitlab:1.0.0'
)

if ($Full) {
    $images += @(
        'ghcr.io/theagentcompany/servers-owncloud:1.0.0',
        'ghcr.io/theagentcompany/servers-plane-admin:1.0.0',
        'ghcr.io/theagentcompany/servers-plane-frontend:1.0.0',
        'ghcr.io/theagentcompany/servers-plane-backend:1.0.0',
        'ghcr.io/theagentcompany/servers-plane-space:1.0.0',
        'ghcr.io/theagentcompany/servers-plane-proxy:1.0.0',
        # minio/minio no longer exists on any registry; built locally below instead
        'bitnamilegacy/minio:2024.11.7',
        'collabora/code:24.04.9.2.1',
        'busybox:1.37.0',
        'docker:27.3.1',
        'valkey/valkey:7.2.5-alpine',
        'postgres:15.7-alpine',
        # smoke-test task image used to verify the evaluation harness
        'ghcr.io/theagentcompany/example-image:1.0.0'
    )
}

function Wait-Docker {
    while ($true) {
        docker info *> $null
        if ($LASTEXITCODE -eq 0) { return }
        Write-Host "Docker daemon not reachable, waiting 15s..."
        Start-Sleep -Seconds 15
    }
}

$failed = @()
$i = 0
foreach ($img in $images) {
    $i++
    Write-Host ""
    Write-Host "[$i/$($images.Count)] Pulling $img ..."
    $ok = $false
    for ($attempt = 1; $attempt -le $Retries; $attempt++) {
        Wait-Docker
        docker pull $img
        if ($LASTEXITCODE -eq 0) { $ok = $true; break }
        Write-Host "  attempt $attempt failed, retrying in 20s..."
        Start-Sleep -Seconds 20
    }
    if (-not $ok) { $failed += $img }
}

# Bitnami removed docker.io/bitnami/mongodb:5.0 in 2025. The published api-server
# image may still reference the old name, so alias the legacy image under it.
docker image inspect bitnamilegacy/mongodb:5.0 *> $null
if ($LASTEXITCODE -eq 0) {
    docker tag bitnamilegacy/mongodb:5.0 docker.io/bitnami/mongodb:5.0
    Write-Host "Tagged bitnamilegacy/mongodb:5.0 as bitnami/mongodb:5.0"
}

# Plane needs minio/minio:RELEASE.2024-11-07T00-52-20Z, which MinIO deleted when it
# archived the community edition. Build a drop-in image from the same release.
if ($Full) {
    docker build -q -t minio/minio:RELEASE.2024-11-07T00-52-20Z (Join-Path $PSScriptRoot '..\minio')
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Built minio/minio:RELEASE.2024-11-07T00-52-20Z replacement"
    } else {
        $failed += 'minio/minio:RELEASE.2024-11-07T00-52-20Z (local build)'
    }
}

Write-Host ""
if ($failed.Count -gt 0) {
    Write-Host "PULL FINISHED WITH FAILURES:"
    $failed | ForEach-Object { Write-Host "  - $_" }
    exit 1
}
Write-Host "ALL IMAGES PULLED SUCCESSFULLY"
