#!/usr/bin/env bash
# One-time setup + start all apps (JPetStore, Restful-Booker, InfluxDB, Grafana)
set -euo pipefail
cd "$(dirname "$0")/.."

command -v docker >/dev/null || { echo "Docker not found. Install Docker Desktop first."; exit 1; }
docker info >/dev/null 2>&1 || { echo "Docker Desktop is not running. Open it and try again."; exit 1; }

echo ">> Starting JPetStore, InfluxDB and Grafana..."
docker compose up -d

if [ ! -d ".apps/restful-booker" ]; then
  echo ">> Downloading Restful-Booker (one time)..."
  mkdir -p .apps
  git clone --depth 1 https://github.com/mwinteringham/restful-booker.git .apps/restful-booker
fi
echo ">> Starting Restful-Booker (first time takes a few minutes)..."
(cd .apps/restful-booker && docker compose up -d --build)

echo ">> Waiting for apps to be ready..."
for i in $(seq 1 60); do
  web=$(curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/jpetstore/actions/Catalog.action || true)
  api=$(curl -s -o /dev/null -w '%{http_code}' http://localhost:3001/ping || true)
  if [ "$web" = "200" ] && [ "$api" = "201" ]; then
    echo ""
    echo "All ready!"
    echo "  JPetStore      : http://localhost:8080/jpetstore"
    echo "  Restful-Booker : http://localhost:3001/booking"
    echo "  Grafana        : http://localhost:3000  (admin / admin)"
    exit 0
  fi
  printf "."; sleep 5
done
echo ""
echo "Apps did not start in 5 minutes. JPetStore=$web  Restful-Booker=$api"
echo "Run 'docker ps' and send the output to Claude."
exit 1
