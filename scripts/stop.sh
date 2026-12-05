#!/usr/bin/env bash
# Stop all apps (frees memory on your Mac)
cd "$(dirname "$0")/.."
docker compose down
[ -d .apps/restful-booker ] && (cd .apps/restful-booker && docker compose down)
echo "All stopped."
