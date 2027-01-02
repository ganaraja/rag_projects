#!/usr/bin/env bash
# Bring up the full The Pharmacovigilance Monitor stack:
#   PostgreSQL + Qdrant (Docker) -> Ollama -> index -> FastAPI -> Vite
# Safe to re-run: already-running components are detected and left alone.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_DIR="$ROOT/.run"
BACKEND_PORT="${BACKEND_PORT:-8011}"
FRONTEND_PORT="${FRONTEND_PORT:-5184}"
OLLAMA_URL="${OLLAMA_URL:-http://localhost:11434}"
OLLAMA_MODEL="${PHARMAVIGILANCE_OLLAMA_MODEL:-qwen3.8:27b}"

if [[ -t 1 ]]; then
  GREEN=$'\033[0;32m'; YELLOW=$'\033[0;33m'; RED=$'\033[0;31m'
  BLUE=$'\033[0;34m'; BOLD=$'\033[1m'; NC=$'\033[0m'
else
  GREEN=""; YELLOW=""; RED=""; BLUE=""; BOLD=""; NC=""
fi

info() { printf '%s==>%s %s\n' "$BLUE" "$NC" "$*"; }
ok()   { printf '%s  ok%s %s\n' "$GREEN" "$NC" "$*"; }
warn() { printf '%s  !!%s %s\n' "$YELLOW" "$NC" "$*"; }
fail() { printf '%s error:%s %s\n' "$RED" "$NC" "$*" >&2; exit 1; }

port_pids() {
  lsof -nP -tiTCP:"$1" -sTCP:LISTEN 2>/dev/null || true
}

wait_for_http() {
  local url="$1" name="$2" timeout="${3:-60}" elapsed=0
  while (( elapsed < timeout )); do
    if curl -fsS --max-time 2 "$url" >/dev/null 2>&1; then
      ok "$name is responding"
      return 0
    fi
    sleep 1
    elapsed=$((elapsed + 1))
  done
  return 1
}

# ---------------------------------------------------------------- preflight
info "Checking prerequisites"
command -v uv     >/dev/null 2>&1 || fail "uv is not installed (https://docs.astral.sh/uv/)"
command -v docker >/dev/null 2>&1 || fail "docker is not installed"
command -v npm    >/dev/null 2>&1 || fail "npm is not installed"
command -v curl   >/dev/null 2>&1 || fail "curl is not installed"
docker info >/dev/null 2>&1 || fail "Docker daemon is not running"
ok "uv, docker, npm, curl available"

mkdir -p "$RUN_DIR"

# ---------------------------------------------------------------- docker
info "Starting PostgreSQL and Qdrant"
docker compose -f "$ROOT/docker-compose.yml" up -d --wait postgres qdrant
ok "PostgreSQL and Qdrant healthy"

# ---------------------------------------------------------------- ollama
info "Checking Ollama"
if curl -fsS --max-time 2 "$OLLAMA_URL/api/tags" >/dev/null 2>&1; then
  ok "Ollama already running"
else
  command -v ollama >/dev/null 2>&1 || fail "Ollama is not installed (https://ollama.com)"
  nohup ollama serve > "$RUN_DIR/ollama.log" 2>&1 &
  echo $! > "$RUN_DIR/ollama.pid"
  # Mark that *we* started it, so stop.sh knows it may shut it down.
  touch "$RUN_DIR/ollama-started"
  if wait_for_http "$OLLAMA_URL/api/tags" "Ollama" 30; then
    ok "Ollama started (pid $(cat "$RUN_DIR/ollama.pid"))"
  else
    warn "Ollama did not respond within 30s; the app will fall back to template answers"
  fi
fi

if curl -fsS --max-time 3 "$OLLAMA_URL/api/tags" 2>/dev/null | grep -q "\"$OLLAMA_MODEL\""; then
  ok "Model $OLLAMA_MODEL is available"
else
  warn "Model $OLLAMA_MODEL is not pulled. Run: ollama pull $OLLAMA_MODEL"
  warn "Until then the app falls back to the deterministic template answer."
fi

# ---------------------------------------------------------------- index
info "Indexing fixture corpus (idempotent)"
uv run --directory "$ROOT" python backend/pipeline/index_pipeline.py
ok "Index pipeline finished"

# ---------------------------------------------------------------- backend
info "Starting FastAPI backend on port $BACKEND_PORT"
if [[ -n "$(port_pids "$BACKEND_PORT")" ]]; then
  ok "Backend already listening on $BACKEND_PORT (left running)"
else
  nohup uv run --directory "$ROOT" uvicorn app.main:app \
    --app-dir backend --host 127.0.0.1 --port "$BACKEND_PORT" \
    > "$RUN_DIR/backend.log" 2>&1 &
  echo $! > "$RUN_DIR/backend.pid"
  if wait_for_http "http://127.0.0.1:$BACKEND_PORT/health/live" "Backend" 60; then
    ok "Backend started (pid $(cat "$RUN_DIR/backend.pid"))"
  else
    warn "Backend did not become healthy; see $RUN_DIR/backend.log"
    tail -n 20 "$RUN_DIR/backend.log" >&2 || true
    exit 1
  fi
fi

# ---------------------------------------------------------------- frontend
info "Starting Vite frontend on port $FRONTEND_PORT"
if [[ -n "$(port_pids "$FRONTEND_PORT")" ]]; then
  ok "Frontend already listening on $FRONTEND_PORT (left running)"
else
  if [[ ! -d "$ROOT/frontend/node_modules" ]]; then
    info "Installing frontend dependencies"
    (cd "$ROOT/frontend" && npm install)
  fi
  nohup npm --prefix "$ROOT/frontend" run dev -- \
    --host 127.0.0.1 --port "$FRONTEND_PORT" \
    > "$RUN_DIR/frontend.log" 2>&1 &
  echo $! > "$RUN_DIR/frontend.pid"
  if wait_for_http "http://127.0.0.1:$FRONTEND_PORT/" "Frontend" 60; then
    ok "Frontend started (pid $(cat "$RUN_DIR/frontend.pid"))"
  else
    warn "Frontend did not become healthy; see $RUN_DIR/frontend.log"
    tail -n 20 "$RUN_DIR/frontend.log" >&2 || true
    exit 1
  fi
fi

# ---------------------------------------------------------------- summary
printf '\n%sThe Pharmacovigilance Monitor is up%s\n' "$BOLD" "$NC"
printf '  UI        http://127.0.0.1:%s\n' "$FRONTEND_PORT"
printf '  API docs  http://127.0.0.1:%s/docs\n' "$BACKEND_PORT"
printf '  Health    http://127.0.0.1:%s/health/ready\n' "$BACKEND_PORT"
printf '  Qdrant    http://localhost:6344/dashboard\n'
printf '  Logs      %s/{backend,frontend,ollama}.log\n' "$RUN_DIR"
printf '\nStop everything with: %s./stop.sh%s\n' "$BOLD" "$NC"
