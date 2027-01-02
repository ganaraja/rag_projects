#!/usr/bin/env bash
# Tear down everything start.sh brought up, leaving no stray processes or
# ports behind so the next ./start.sh comes up cleanly.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_DIR="$ROOT/.run"
BACKEND_PORT="${BACKEND_PORT:-8006}"
FRONTEND_PORT="${FRONTEND_PORT:-5179}"

if [[ -t 1 ]]; then
  GREEN=$'\033[0;32m'; YELLOW=$'\033[0;33m'; RED=$'\033[0;31m'
  BLUE=$'\033[0;34m'; BOLD=$'\033[1m'; NC=$'\033[0m'
else
  GREEN=""; YELLOW=""; RED=""; BLUE=""; BOLD=""; NC=""
fi

info() { printf '%s==>%s %s\n' "$BLUE" "$NC" "$*"; }
ok()   { printf '%s  ok%s %s\n' "$GREEN" "$NC" "$*"; }
warn() { printf '%s  !!%s %s\n' "$YELLOW" "$NC" "$*"; }

port_pids() {
  lsof -nP -tiTCP:"$1" -sTCP:LISTEN 2>/dev/null || true
}

# Terminate a pid politely, then forcefully if it refuses to go.
kill_pid() {
  local pid="$1" label="$2" waited=0
  [[ -z "$pid" ]] && return 0
  kill -0 "$pid" 2>/dev/null || return 0
  kill "$pid" 2>/dev/null || true
  while kill -0 "$pid" 2>/dev/null && (( waited < 10 )); do
    sleep 0.5
    waited=$((waited + 1))
  done
  if kill -0 "$pid" 2>/dev/null; then
    kill -9 "$pid" 2>/dev/null || true
    warn "$label (pid $pid) needed SIGKILL"
  fi
  ok "$label stopped (pid $pid)"
}

# Kill whatever is listening on a port, whether or not we have its pid file.
stop_port() {
  local port="$1" label="$2" pids
  pids="$(port_pids "$port")"
  if [[ -z "$pids" ]]; then
    ok "$label not running on port $port"
    return 0
  fi
  for pid in $pids; do
    kill_pid "$pid" "$label"
  done
}

# ---------------------------------------------------------------- frontend
info "Stopping frontend"
if [[ -f "$RUN_DIR/frontend.pid" ]]; then
  kill_pid "$(cat "$RUN_DIR/frontend.pid")" "Frontend"
  rm -f "$RUN_DIR/frontend.pid"
fi
stop_port "$FRONTEND_PORT" "Frontend"

# ---------------------------------------------------------------- backend
info "Stopping backend"
if [[ -f "$RUN_DIR/backend.pid" ]]; then
  kill_pid "$(cat "$RUN_DIR/backend.pid")" "Backend"
  rm -f "$RUN_DIR/backend.pid"
fi
stop_port "$BACKEND_PORT" "Backend"

# ---------------------------------------------------------------- ollama
info "Stopping Ollama (only if start.sh started it)"
if [[ -f "$RUN_DIR/ollama-started" ]]; then
  if [[ -f "$RUN_DIR/ollama.pid" ]]; then
    kill_pid "$(cat "$RUN_DIR/ollama.pid")" "Ollama"
    rm -f "$RUN_DIR/ollama.pid"
  fi
  # `ollama serve` can leave a child runner behind; clear any stragglers.
  pkill -f "ollama serve" 2>/dev/null || true
  rm -f "$RUN_DIR/ollama-started"
else
  ok "Ollama was already running before start.sh; leaving it up"
fi

# ---------------------------------------------------------------- docker
info "Stopping PostgreSQL and Qdrant"
if docker compose -f "$ROOT/docker-compose.yml" ps -q 2>/dev/null | grep -q .; then
  docker compose -f "$ROOT/docker-compose.yml" down
  ok "Containers stopped (volumes preserved)"
else
  ok "Containers already stopped"
fi

# ---------------------------------------------------------------- verify
info "Verifying ports are free"
leftover=0
for port in "$BACKEND_PORT" "$FRONTEND_PORT"; do
  if [[ -n "$(port_pids "$port")" ]]; then
    warn "Port $port is still in use by: $(port_pids "$port" | tr '\n' ' ')"
    leftover=1
  else
    ok "Port $port is free"
  fi
done

rm -rf "$RUN_DIR"

if (( leftover )); then
  printf '\n%sSome processes are still holding ports.%s\n' "$RED" "$NC" >&2
  exit 1
fi

printf '\n%sAll The Clinical Trial Matchmaker processes stopped.%s\n' "$BOLD" "$NC"
printf 'Data volumes are preserved; run ./start.sh to bring the stack back up.\n'
printf 'To also delete the database and vector data: docker compose down -v\n'
