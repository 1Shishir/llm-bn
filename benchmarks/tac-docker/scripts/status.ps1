# Shows TheAgentCompany containers and service health.

Write-Host "== Containers"
docker ps -a --filter "name=api-server" --format "table {{.Names}}\t{{.Status}}"
foreach ($project in 'theagentcompany', 'plane-app') {
    docker ps -a --filter "label=com.docker.compose.project=$project" --format "table {{.Names}}\t{{.Status}}"
}

Write-Host ""
Write-Host "== Health (queried inside the Docker VM via api-server)"
# Default stack is GitLab + RocketChat. ownCloud and Plane are checked only if running.
$services = @('rocketchat', 'gitlab')
$names = docker ps -a --format "{{.Names}}"
if ($names -match 'owncloud') { $services += 'owncloud' }
if ($names -match 'plane') { $services += 'plane' }
foreach ($svc in $services) {
    $c = docker exec api-server curl -s -o /dev/null -w "%{http_code}" --max-time 60 "http://localhost:2999/api/healthcheck/$svc" 2>$null
    if (-not $c) { $c = '000' }
    $color = if ($c -eq '200') { 'Green' } else { 'Yellow' }
    Write-Host ("  {0,-11} HTTP {1}" -f $svc, $c) -ForegroundColor $color
}
