#!/usr/bin/env bash
# Run a test in NON-GUI mode and build the HTML report.
# Usage: ./scripts/run.sh smoke|load|stress|spike|soak|showcase
set -euo pipefail
cd "$(dirname "$0")/.."

SCENARIO="${1:-smoke}"
[ -f "scenarios/$SCENARIO.properties" ] || { echo "Unknown scenario: $SCENARIO (use smoke, load, stress, spike, soak or showcase)"; exit 1; }

# Find JMeter: $JMETER_HOME/bin/jmeter first, then 'jmeter' on PATH
if [ -n "${JMETER_HOME:-}" ] && [ -x "$JMETER_HOME/bin/jmeter" ]; then
  JMETER="$JMETER_HOME/bin/jmeter"
elif command -v jmeter >/dev/null; then
  JMETER="$(command -v jmeter)"
else
  echo "JMeter not found. Run:  export JMETER_HOME=/path/to/apache-jmeter-5.6.3"; exit 1
fi

# More memory for JMeter itself (never run big tests in GUI mode)
export HEAP="${HEAP:--Xms1g -Xmx2g -XX:MaxMetaspaceSize=256m}"

# Total users from the scenario file (web + API) -> used in folder names
prop() { grep -E "^$1=" "scenarios/$SCENARIO.properties" | tail -1 | cut -d= -f2 | tr -d '[:space:]'; }
WEB_USERS="$(prop web.users)"; API_USERS="$(prop api.users)"
USERS=$(( ${WEB_USERS:-0} + ${API_USERS:-0} ))

STAMP="$(date +%Y%m%d_%H%M%S)"
PROJECT="$(cat config/project.name 2>/dev/null || basename "$PWD")"
NAME="${PROJECT}_${SCENARIO}_${USERS}users_${STAMP}"
OUT="results/${NAME}"
mkdir -p "$OUT" reports

# Record app server CPU / RAM every 5 s while the test runs (docker stats)
if command -v docker >/dev/null; then
  echo "time,container,cpu_percent,mem_usage,mem_percent" > "$OUT/server_stats.csv"
  ( while true; do
      docker stats --no-stream --format "{{.Name}},{{.CPUPerc}},{{.MemUsage}},{{.MemPerc}}" 2>/dev/null \
        | sed "s/^/$(date +%H:%M:%S),/" >> "$OUT/server_stats.csv"
      sleep 5
    done ) &
  MONITOR_PID=$!
  trap 'kill $MONITOR_PID 2>/dev/null || true' EXIT
fi

echo ">> Running '$SCENARIO' test with $USERS users ($WEB_USERS web + $API_USERS API) in non-GUI mode..."
"$JMETER" -n \
  -t MsTech_Performance_Suite.jmx \
  -q config/report.properties \
  -q "scenarios/$SCENARIO.properties" \
  -l "$OUT/results.jtl" \
  -j "$OUT/jmeter.log" \
  -e -o "reports/${NAME}"

echo ""
echo "Done."
echo "  Raw results : $OUT/results.jtl   <- send this file to Claude"
echo "  Log file    : $OUT/jmeter.log"
echo "  Server CPU/RAM : $OUT/server_stats.csv   <- send this too"
echo "  HTML report : reports/${NAME}/index.html"
if command -v python3 >/dev/null; then
  python3 scripts/sla_check.py "$OUT/results.jtl" | tee "$OUT/summary.txt" || true
fi
open "reports/${NAME}/index.html" 2>/dev/null || true
