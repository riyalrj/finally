$ErrorActionPreference = "Stop"

$ContainerName = "finally"
$ImageName = "finally"
$Port = 8000
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir

$BuildFlag = $false
$OpenBrowser = $false

foreach ($arg in $args) {
    if ($arg -eq "--build") { $BuildFlag = $true }
    if ($arg -eq "--open") { $OpenBrowser = $true }
}

try { docker info 2>$null | Out-Null }
catch {
    Write-Host "Error: Docker is not installed or not running. Start Docker Desktop and try again."
    exit 1
}

$imageExists = docker image inspect $ImageName 2>$null
if ($BuildFlag -or (-not $imageExists)) {
    Write-Host "Building Docker image..."
    docker build -t $ImageName $ProjectDir
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

$existing = docker ps -a --format '{{.Names}}' | Where-Object { $_ -eq $ContainerName }
if ($existing) {
    Write-Host "Stopping existing container..."
    docker stop $ContainerName 2>$null | Out-Null
    docker rm $ContainerName 2>$null | Out-Null
}

Write-Host "Starting FinAlly..."
docker run -d `
    --name $ContainerName `
    -p "${Port}:8000" `
    -v finally-data:/app/db `
    --env-file "${ProjectDir}\.env" `
    $ImageName

if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "FinAlly is running at http://localhost:${Port}"

if ($OpenBrowser) {
    Start-Process "http://localhost:${Port}"
}
