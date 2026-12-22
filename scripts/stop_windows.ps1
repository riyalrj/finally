$ErrorActionPreference = "Stop"

$ContainerName = "finally"

$existing = docker ps -a --format '{{.Names}}' | Where-Object { $_ -eq $ContainerName }
if ($existing) {
    Write-Host "Stopping FinAlly..."
    docker stop $ContainerName 2>$null | Out-Null
    docker rm $ContainerName 2>$null | Out-Null
    Write-Host "FinAlly stopped."
} else {
    Write-Host "FinAlly is not running."
}
