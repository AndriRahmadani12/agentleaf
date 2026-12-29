#!/usr/bin/env bash
# usage: ./run.sh [dev|setup|be|fe|test]   (default: dev)
# env:   BE_PORT=8543 FE_PORT=3753
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BE_DIR="$ROOT/backend"
FE_DIR="$ROOT/frontend"
BE_PORT="${BE_PORT:-8543}"
FE_PORT="${FE_PORT:-3753}"

if [[ -x "$BE_DIR/.venv/Scripts/python.exe" ]]; then
  PY="$BE_DIR/.venv/Scripts/python.exe"
else
  PY="$BE_DIR/.venv/bin/python"
fi

info() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

port_busy() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }

setup_be() {
  [[ -f "$BE_DIR/.env" ]] || fail "backend/.env is missing, copy backend/.env.example and fill it in"
  if [[ ! -x "$PY" ]]; then
    info "creating backend venv"
    if command -v uv >/dev/null; then
      uv venv --python 3.12 "$BE_DIR/.venv"
    else
      python -m venv "$BE_DIR/.venv"
    fi
    [[ -x "$BE_DIR/.venv/Scripts/python.exe" ]] && PY="$BE_DIR/.venv/Scripts/python.exe" || PY="$BE_DIR/.venv/bin/python"
  fi
  if ! "$PY" -c "import app.main" 2>/dev/null; then
    info "installing backend dependencies"
    if command -v uv >/dev/null; then
      (cd "$BE_DIR" && uv pip install --python "$PY" -e ".[dev]")
    else
      (cd "$BE_DIR" && "$PY" -m pip install -e ".[dev]")
    fi
  fi
  info "applying database migrations"
  (cd "$BE_DIR" && "$PY" -m alembic upgrade head)
}

setup_fe() {
  if [[ ! -d "$FE_DIR/node_modules" ]]; then
    info "installing frontend dependencies"
    (cd "$FE_DIR" && npm install)
  fi
}

run_be() {
  port_busy "$BE_PORT" && fail "port $BE_PORT is already in use, stop that process or set BE_PORT"
  cd "$BE_DIR" && exec "$PY" -m uvicorn app.main:app --port "$BE_PORT" --reload --timeout-graceful-shutdown 5
}

run_fe() {
  port_busy "$FE_PORT" && fail "port $FE_PORT is already in use, stop that process or set FE_PORT"
  cd "$FE_DIR" && NEXT_PUBLIC_API_URL="http://localhost:$BE_PORT" exec node node_modules/next/dist/bin/next dev --turbopack --port "$FE_PORT"
}

PIDS=()

# dev() checks both ports are free before starting, so whatever listens on them now is ours
kill_port() {
  local port="$1" pid
  if command -v taskkill >/dev/null; then
    for pid in $(netstat -ano | awk -v p=":$port" '$2 ~ p"$" && $4 == "LISTENING" {print $5}' | sort -u); do
      taskkill //F //T //PID "$pid" >/dev/null 2>&1 || true
    done
  elif command -v lsof >/dev/null; then
    lsof -ti "tcp:$port" -sTCP:LISTEN | xargs -r kill 2>/dev/null || true
  fi
}

stop_all() {
  local code="${1:-$?}"
  trap - INT TERM EXIT
  info "stopping"
  for pid in "${PIDS[@]}"; do
    # on Git Bash a plain kill leaves the native python/node children running, so kill the windows process tree
    if [[ -f "/proc/$pid/winpid" ]]; then
      taskkill //F //T //PID "$(cat "/proc/$pid/winpid")" >/dev/null 2>&1 || true
    else
      pkill -P "$pid" 2>/dev/null || true
      kill "$pid" 2>/dev/null || true
    fi
  done
  kill_port "$BE_PORT"
  kill_port "$FE_PORT"
  wait 2>/dev/null || true
  exit "$code"
}

prefixed() {
  local tag="$1"
  shift
  ("$@" 2>&1 | while IFS= read -r line; do printf '%s %s\n' "$tag" "$line"; done) &
  PIDS+=("$!")
}

announce_when_ready() {
  for _ in $(seq 1 60); do
    if port_busy "$BE_PORT" && port_busy "$FE_PORT"; then
      info "ready: app http://localhost:$FE_PORT  api http://localhost:$BE_PORT/docs  (ctrl+c to stop)"
      return
    fi
    sleep 1
  done
}

dev() {
  setup_be
  setup_fe
  port_busy "$BE_PORT" && fail "port $BE_PORT is already in use, stop that process or set BE_PORT"
  port_busy "$FE_PORT" && fail "port $FE_PORT is already in use, stop that process or set FE_PORT"
  trap 'stop_all 130' INT
  trap 'stop_all 143' TERM
  trap 'stop_all' EXIT
  prefixed $'\033[35m[be]\033[0m' run_be
  prefixed $'\033[36m[fe]\033[0m' run_fe
  announce_when_ready &
  PIDS+=("$!")
  wait -n "${PIDS[@]:0:2}" || true
  fail "a server exited, see the log above"
}

run_tests() {
  setup_be
  setup_fe
  info "backend tests"
  (cd "$BE_DIR" && "$PY" -m pytest -q && "$PY" -m mypy app)
  info "frontend checks"
  (cd "$FE_DIR" && npx tsc --noEmit && npm run lint)
}

case "${1:-dev}" in
  dev) dev ;;
  setup) setup_be && setup_fe ;;
  be) setup_be && run_be ;;
  fe) setup_fe && run_fe ;;
  test) run_tests ;;
  *) fail "unknown command '$1', use dev, setup, be, fe or test" ;;
esac
