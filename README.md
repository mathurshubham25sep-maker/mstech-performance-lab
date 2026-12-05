# M's-Tech Performance Lab

A complete Apache JMeter performance testing suite by **M's-Tech (Mathur's Technologies)**, Jaipur.
It load-tests two open-source demo applications that run on your own machine:

| App | What it is | Why it is used |
|---|---|---|
| **JPetStore** | Demo online pet shop (Java, Stripes framework) | Real web flow: browse, search, login, cart, checkout, registration, with sessions and hidden form tokens |
| **Restful-Booker** | Demo hotel booking REST API | Token authentication and full CRUD with JSON |

Both apps are built for testing practice, so heavy load harms no one. All test data is fictional.

---

## Latest report

**[Performance Test Report: 100 concurrent users](https://mathurshubham25sep-maker.github.io/mstech-performance-lab/)** (5 Dec 2026)

- 40,410 requests in 10 minutes, p95 response time 12 ms, error rate 0.04%, SLA passed
- Found one real defect: order confirmation returns HTTP 500 when orders overlap (16 of 1,769 orders), reproduced in 2 of 2 runs
- Full JMeter HTML dashboard: [docs/dashboard](https://mathurshubham25sep-maker.github.io/mstech-performance-lab/dashboard/)

Build the report for any run: `python3 scripts/make_report.py results/<run-folder>`

Also on the M's-Tech website: [mathurstech.com/performance-report](https://mathurstech.com/performance-report/)

### Run on GitHub and publish to the website

GitHub → **Actions** → **Run test and publish report** → **Run workflow** → pick a scenario.
GitHub's server starts both apps, runs the test in non-GUI mode, checks the SLA, and pushes the JMeter
HTML dashboard to [mathurstech.com/performance-report/latest-run](https://mathurstech.com/performance-report/latest-run/).
One-time setup: add a `WEBSITE_DEPLOY_TOKEN` secret (steps are at the top of `.github/workflows/publish-report.yml`).

---

## Quick start (macOS / Linux)

```bash
# 1. Start all apps (needs Docker Desktop running)
./scripts/setup.sh

# 2. First run a 1-minute smoke test to check the script works
./scripts/run.sh smoke

# 3. Then run the real tests
./scripts/run.sh load      # 10 min normal traffic
./scripts/run.sh stress    # 15 min, users rise to find the breaking point
./scripts/run.sh spike     # 5 min, 120 users arrive in 10 seconds
./scripts/run.sh soak      # 1 hour steady load
./scripts/run.sh showcase  # 100 users (80 web + 20 API), 10 min

# 4. Stop everything
./scripts/stop.sh
```

Each run creates `results/<scenario>_<time>/results.jtl` and an HTML dashboard in `reports/<scenario>_<time>/index.html`.

The exact command used by `run.sh` (non-GUI mode):

```bash
jmeter -n -t MsTech_Performance_Suite.jmx \
  -q config/report.properties -q scenarios/load.properties \
  -l results/load.jtl -j results/jmeter.log -e -o reports/load
```

Any setting can be overridden from the command line, for example `-Jweb.users=50 -Jduration=300`.

Requirements: Apache JMeter 5.6.3, Java 11+, Docker Desktop. No JMeter plugins needed.

---

## Workload model

| Thread group | Users (load) | Flow |
|---|---|---|
| setUp | 1 | Health check of both apps. The test stops if an app is down. |
| TG01 Web Shoppers | 30 | Home → browse a category **or** search (random) → product → item. 40% sign in, add 1–3 items, check out and sign out. 10% register a new account. |
| TG02 API Clients | 10 | Get token once → create → read → update (PUT) → partial update (PATCH) → search → delete. Paced at a fixed request rate. |
| tearDown | 1 | Writes a summary (orders placed, test length) to the log. |

Think time of 1–3 s sits between user steps. Transactions are named `WEB_xx_…` and `API_xx_…` so the report reads like a business flow.

## Test types

| Scenario | Users (web + API) | Ramp-up | Duration | Purpose |
|---|---|---|---|---|
| smoke | 2 + 1 | 5 s | 1 min | Check the script works |
| load | 30 + 10 | 60 s | 10 min | Expected normal traffic |
| stress | 150 + 40 | 10 min | 15 min | Find the breaking point |
| spike | 120 + 30 | 10 s | 5 min | Sudden traffic burst |
| soak | 20 + 5 | 60 s | 60 min | Memory leaks and slow degradation |
| showcase | 80 + 20 | 2 min | 10 min | 100 concurrent users for the published report |

## Pass / fail criteria (SLA)

- Every request: response time under `sla.response.ms` (Duration Assertion)
- Every transaction: p95 under 2 s for load, 3 s for the other scenarios (`scripts/sla_check.py`)
- Error rate under 1%
- APDEX: satisfied under 1 s, tolerated under 3 s (HTML report)

---

## JMeter topics covered

| Area | Where it is used |
|---|---|
| Test Plan, setUp / tearDown thread groups, tearDown on shutdown | Test plan root |
| Thread Group with scheduler (users, ramp-up, duration from properties) | TG01, TG02 |
| HTTP Request: GET, POST form, POST/PUT/PATCH/DELETE JSON body, embedded resources | All samplers |
| HTTP Request Defaults, Header Manager, Cookie Manager, Cache Manager | Config in each thread group |
| User Defined Variables and properties `${__P()}` | `ctx`, every scenario setting |
| CSV Data Set Config (4 files, recycle, share mode) | `data/` |
| Counter, Random Variable | API booking reference and price |
| Correlation – **Regular Expression Extractor** (random match) | categoryId, productId, itemId |
| Correlation – **CSS Selector Extractor** (Stripes `_sourcePage` and `__fp` form tokens) | Every form POST |
| Correlation – **Boundary Extractor** | Order number |
| Correlation – **JSON Extractor** (single and all matches) | token, bookingid, search results |
| Response, Response Code, Duration, Size, JSON and JSR223 assertions | Throughout |
| Transaction Controller | Every business step |
| Throughput Controller (workload mix 40% / 10%) | Buyers, New customers |
| Random Controller | Browse or search |
| Loop Controller (random 1–3) | Add to cart |
| If Controller (data guard and token guard) | Registration, API flow |
| Once Only Controller | API login once per user |
| ForEach Controller | Open first 3 search results |
| Groovy JSR223 Pre/Post-Processor, Sampler and Assertion | JSON body builder, order counter, data validation |
| Functions: `__P`, `__Random`, `__jexl3`, `__timeShift`, `__intSum` | Throughout |
| Flow Control Action + Uniform Random Timer (think time) | Between steps |
| Constant Throughput Timer (pacing) | API thread group |
| Backend Listener → InfluxDB → Grafana (live dashboard) | Test plan root |
| Non-GUI execution, HTML dashboard, APDEX, custom report settings | `scripts/run.sh`, `config/report.properties` |
| SLA gate with p90/p95/p99 | `scripts/sla_check.py` |
| Client-style HTML report generated from the results | `scripts/make_report.py` → `docs/index.html` |
| Server monitoring (container CPU and RAM every 5 s) | `scripts/run.sh` → `server_stats.csv` |
| CI/CD – GitHub Actions smoke test on every pull request | `.github/workflows/performance-smoke.yml` |
| Load, stress, spike and soak scenarios | `scenarios/` |
| Docker test environment | `docker-compose.yml`, `scripts/setup.sh` |

### Also documented (not automated here)

- **Recording:** JMeter HTTP(S) Test Script Recorder or the BlazeMeter Chrome extension can record a browser flow. This suite is hand-built for cleaner, maintainable scripts.
- **Distributed testing:** for loads one machine cannot create, start `jmeter-server` on worker machines and run
  `jmeter -n -t MsTech_Performance_Suite.jmx -R worker1,worker2 -q scenarios/stress.properties -l results.jtl`.
  CSV files must be copied to every worker.

---

## Live dashboard (Grafana)

1. `./scripts/setup.sh` starts InfluxDB and Grafana.
2. Open http://localhost:3000 (admin / admin). The InfluxDB data source is already set up.
3. Dashboards → New → Import → enter **5496** (Apache JMeter Dashboard) → choose `InfluxDB-JMeter`.
4. Run any test and watch it live.

## Project structure

```
MsTech_Performance_Suite.jmx   main test plan
data/                          fictional CSV test data
scenarios/                     smoke, load, stress, spike, soak settings
config/report.properties       result file and HTML report settings
scripts/                       setup, run, stop, SLA check, report builder
docs/                          published report (GitHub Pages)
grafana/                       Grafana data source
docker-compose.yml             JPetStore, InfluxDB, Grafana
.github/workflows/             CI smoke test
```

## Good practices followed

- Relative paths only; runs on macOS, Linux and Windows
- No passwords, tokens or personal data in the repository
- Debug listener (View Results Tree) disabled; results go to `.jtl` only
- Groovy instead of BeanShell for speed
- Think time and pacing so load looks like real users, not a flood

---

© M's-Tech (Mathur's Technologies) · https://mathurstech.com · founder@mathurstech.com
