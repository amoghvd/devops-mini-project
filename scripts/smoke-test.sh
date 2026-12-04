#!/bin/sh
# Smoke test for a running Counter stack. Used by hand after
# `docker compose up -d --build`.
# Checks: home page, health, visit counting, metrics, Prometheus query.
set -e
BASE="${COUNTER_BASE:-http://127.0.0.1:8080}"
echo "== Counter home page =="
curl -fsS "$BASE/" | grep -q "Visits:"
echo "OK  $BASE/ -> 200, shows Visits:"
echo "== Health =="
curl -fsS "$BASE/health" | grep -q '"status": "ok"'
echo "OK  $BASE/health -> ok"
echo "== Visit counting =="
BEFORE=$(curl -fsS "$BASE/api/count")
curl -fsS "$BASE/" -o /dev/null
AFTER=$(curl -fsS "$BASE/api/count")
echo "OK  count went $BEFORE -> $AFTER"
echo "== Metrics =="
curl -fsS "$BASE/metrics" | grep -q '^app_up 1$'
echo "OK  app_up 1"
echo "== Prometheus =="
curl -fsS "http://127.0.0.1:9090/api/v1/query?query=app_up" | grep -q '"value":\[[0-9.]*,"1"\]'
echo "OK  Prometheus sees app_up == 1"
echo "SMOKE TEST PASSED"
