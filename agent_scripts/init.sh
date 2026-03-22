#!/usr/bin/env bash
# agent_scripts/init.sh
#
# Agent-facing script for initialising and inspecting the local Home Assistant
# Docker environment.  Run this at the start of an agentic session to ensure
# the container is up and to surface enough context to reason about the
# current state of the service.
#
# Usage:
#   bash agent_scripts/init.sh            # auto-build & start if not running
#   bash agent_scripts/init.sh --status   # status check only, no side-effects
#   bash agent_scripts/init.sh --restart  # force rebuild and restart

set -euo pipefail

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
CONTAINER_NAME="homeassistant-dev"
LOG_LINES=50          # tail lines shown to the agent
MODE="${1:-}"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
section() { echo; echo "=== $* ==="; echo; }

container_running() {
  docker ps --filter "name=^/${CONTAINER_NAME}$" --filter "status=running" \
    --format "{{.Names}}" | grep -q "^${CONTAINER_NAME}$"
}

container_exists() {
  docker ps -a --filter "name=^/${CONTAINER_NAME}$" \
    --format "{{.Names}}" | grep -q "^${CONTAINER_NAME}$"
}

# ---------------------------------------------------------------------------
# Status report (always printed)
# ---------------------------------------------------------------------------
print_status() {
  section "Container status"
  if container_running; then
    echo "STATUS: running"
    docker ps --filter "name=^/${CONTAINER_NAME}$" \
      --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
  elif container_exists; then
    echo "STATUS: stopped"
    docker ps -a --filter "name=^/${CONTAINER_NAME}$" \
      --format "table {{.Names}}\t{{.Status}}"
  else
    echo "STATUS: not found"
  fi
}

print_logs() {
  section "Recent logs (last ${LOG_LINES} lines)"
  if container_running || container_exists; then
    docker logs --tail "${LOG_LINES}" "${CONTAINER_NAME}" 2>&1 || true
  else
    echo "(no container to fetch logs from)"
  fi
}

print_image_info() {
  section "Image in use"
  if container_exists; then
    IMAGE=$(docker inspect "${CONTAINER_NAME}" \
      --format "{{.Config.Image}}" 2>/dev/null || echo "unknown")
    echo "Image: ${IMAGE}"
    docker image inspect "${IMAGE}" \
      --format "Created: {{.Created}}  Size: {{.Size}} bytes" 2>/dev/null || true
  fi
}

# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------
ensure_running() {
  if container_running; then
    echo "Container is already running — nothing to do."
    return
  fi

  section "Starting Home Assistant"

  # Build if the dev image doesn't exist yet
  IMAGE="${HA_DEV_IMAGE:-home-assistant-dev:local}"
  if ! docker image inspect "${IMAGE}" &>/dev/null; then
    echo "Image '${IMAGE}' not found locally — building now..."
    make build
  else
    echo "Image '${IMAGE}' found — skipping build."
  fi

  make up
  echo "Waiting for container to become healthy..."
  for i in $(seq 1 12); do
    sleep 5
    if container_running; then
      echo "Container is up after $((i * 5))s."
      return
    fi
  done
  echo "WARNING: container did not reach running state within 60 s — check logs above."
}

do_restart() {
  section "Rebuilding and restarting"
  make restart
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
echo "Home Assistant local dev environment — init.sh"
echo "Timestamp: $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
echo "Working directory: $(pwd)"

case "${MODE}" in
  --status)
    print_status
    print_image_info
    print_logs
    ;;
  --restart)
    do_restart
    print_status
    print_image_info
    print_logs
    ;;
  *)
    ensure_running
    print_status
    print_image_info
    print_logs
    ;;
esac

section "Available Makefile targets"
make help
