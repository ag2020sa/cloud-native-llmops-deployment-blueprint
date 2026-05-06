#!/usr/bin/env bash
set -euo pipefail

COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-llmops_blueprint_smoke}"
API_HOST_PORT="${API_HOST_PORT:-18000}"
BASE_URL="${BASE_URL:-http://127.0.0.1:${API_HOST_PORT}}"
ADMIN_KEY="${LLMOPS_ADMIN_API_KEY:-replace-with-demo-admin-key}"
SMOKE_BUILD="${SMOKE_BUILD:-true}"
export API_HOST_PORT

cleanup() {
  docker compose -p "$COMPOSE_PROJECT_NAME" down --remove-orphans >/dev/null 2>&1 || true
  if [[ -f .env.smoke.backup ]]; then
    mv .env.smoke.backup .env
  elif [[ "${CREATED_ENV:-false}" == "true" ]]; then
    rm -f .env
  fi
  rm -f .env.smoke
}
trap cleanup EXIT

wait_for_http() {
  local url="$1"
  local attempts="${2:-60}"
  for _ in $(seq 1 "$attempts"); do
    if curl -fsS "$url" >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  echo "Timed out waiting for $url" >&2
  return 1
}

require_json_field() {
  local field="$1"
  local payload
  payload="$(cat)"
  JSON_PAYLOAD="$payload" python3 - "$field" <<'PY'
import json
import os
import sys

field = sys.argv[1]
payload = json.loads(os.environ["JSON_PAYLOAD"])
value = payload
for part in field.split("."):
    value = value[part]
if value in (None, "", [], {}):
    raise SystemExit(f"Missing or empty field: {field}")
PY
}

if [[ -f .env ]]; then
  cp .env .env.smoke.backup
else
  CREATED_ENV=true
fi
cp .env.example .env
cp .env.example .env.smoke
compose_up=(docker compose -p "$COMPOSE_PROJECT_NAME" --env-file .env.smoke up -d)
if [[ "$SMOKE_BUILD" == "true" ]]; then
  compose_up+=(--build)
fi
"${compose_up[@]}"

wait_for_http "$BASE_URL/health"

ready_payload="$(curl -fsS "$BASE_URL/ready")"
printf '%s' "$ready_payload" | require_json_field "dependencies.qdrant.status"
printf '%s' "$ready_payload" | require_json_field "dependencies.redis.status"
printf '%s' "$ready_payload" | require_json_field "dependencies.postgres.status"

index_payload="$(curl -fsS -X POST "$BASE_URL/v1/admin/index/build" \
  -H "Content-Type: application/json" \
  -H "X-Admin-API-Key: $ADMIN_KEY" \
  -d '{"source_id":"compose_smoke_policy","title":"Compose Smoke Policy","text":"يجب أن تتضمن إجابات الموارد البشرية مصادر موثوقة واستشهادات واضحة وإخلاء مسؤولية عند الحاجة.","language":"ar","source_version":"v1"}')"
printf '%s' "$index_payload" | require_json_field "status"

rag_payload="$(curl -fsS -X POST "$BASE_URL/v1/rag/query" \
  -H "Content-Type: application/json" \
  -d '{"message":"ما المطلوب عند الإجابة على سؤال موارد بشرية؟"}')"
printf '%s' "$rag_payload" | require_json_field "audit_event_id"
printf '%s' "$rag_payload" | require_json_field "citations"

eval_payload="$(curl -fsS -X POST "$BASE_URL/v1/evals/run")"
printf '%s' "$eval_payload" | require_json_field "status"

echo "Docker Compose smoke test passed."
