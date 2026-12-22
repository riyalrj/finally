#!/usr/bin/env bash
set -euo pipefail

CONTAINER_NAME="finally"
IMAGE_NAME="finally"
PORT=8000
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed or not in PATH."
    exit 1
fi

if ! docker info &> /dev/null; then
    echo "Error: Docker daemon is not running. Start Docker Desktop and try again."
    exit 1
fi

BUILD_FLAG=false
OPEN_BROWSER=false

for arg in "$@"; do
    case "$arg" in
        --build) BUILD_FLAG=true ;;
        --open) OPEN_BROWSER=true ;;
    esac
done

if [[ "$BUILD_FLAG" == true ]] || ! docker image inspect "$IMAGE_NAME" &> /dev/null; then
    echo "Building Docker image..."
    docker build -t "$IMAGE_NAME" "$PROJECT_DIR"
fi

if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo "Stopping existing container..."
    docker stop "$CONTAINER_NAME" &> /dev/null || true
    docker rm "$CONTAINER_NAME" &> /dev/null || true
fi

echo "Starting FinAlly..."
docker run -d \
    --name "$CONTAINER_NAME" \
    -p "${PORT}:8000" \
    -v finally-data:/app/db \
    --env-file "${PROJECT_DIR}/.env" \
    "$IMAGE_NAME"

echo "FinAlly is running at http://localhost:${PORT}"

if [[ "$OPEN_BROWSER" == true ]]; then
    if command -v open &> /dev/null; then
        open "http://localhost:${PORT}"
    elif command -v xdg-open &> /dev/null; then
        xdg-open "http://localhost:${PORT}"
    fi
fi
