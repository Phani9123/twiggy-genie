#!/usr/bin/env bash
set -Eeuo pipefail

: "${DATABASE_URL:?DATABASE_URL must be set}"
: "${GEMINI_API_KEY:?GEMINI_API_KEY must be set}"
: "${GEMINI_MODEL:?GEMINI_MODEL must be set}"
: "${PORT:=10000}"
[[ "$PORT" =~ ^[0-9]+$ ]] || { echo "Invalid PORT"; exit 1; }
export API_BASE_URL=http://127.0.0.1:8002
export MCP_BASE_URL=http://127.0.0.1:8001/mcp
export NO_PROXY=localhost,127.0.0.1,::1

# Idempotent inserts and create_all; never delete orders/users on restart.
python -m backend.seed

pids=()
cleanup() {
  local code=$?
  trap - EXIT INT TERM
  if (("${#pids[@]}")); then kill "${pids[@]}" 2>/dev/null || true; wait "${pids[@]}" 2>/dev/null || true; fi
  exit "$code"
}
trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT

python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8002 & pids+=("$!")
python -m uvicorn mcp_server.server:app --host 127.0.0.1 --port 8001 & pids+=("$!")

# Start the public listener only when both internal services respond.
ready=0
for _ in {1..60}; do
  if curl -fsS --max-time 3 http://127.0.0.1:8002/health >/dev/null &&
    [[ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 http://127.0.0.1:8001/mcp)" == "401" ]]; then
      ready=1
      break
  fi
  sleep 1
done
[[ "$ready" == "1" ]] || { echo "Internal services did not start"; exit 1; }
sed "s/__PORT__/${PORT}/g" deployment/nginx.conf >/tmp/twiggy-nginx.conf
nginx -c /tmp/twiggy-nginx.conf -g 'daemon off;' & pids+=("$!")
wait -n "${pids[@]}"
