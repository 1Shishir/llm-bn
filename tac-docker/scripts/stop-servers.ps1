# Stops and removes TheAgentCompany server containers (api-server, compose project
# "theagentcompany", and Plane's "plane-app"). Only touches these projects.
# Data is not worth keeping: start-servers.ps1 resets every service anyway.

docker rm -f api-server 2>$null | Out-Null

foreach ($project in 'theagentcompany', 'plane-app') {
    $ids = docker ps -aq --filter "label=com.docker.compose.project=$project"
    if ($ids) {
        Write-Host "Removing $project containers..."
        docker rm -f $ids | Out-Null
    }
}

# leftover OpenHands task runtimes, if an evaluation was interrupted
$rt = docker ps -aq --filter "name=openhands-runtime"
if ($rt) { docker rm -f $rt | Out-Null }

Write-Host "TheAgentCompany servers stopped."
