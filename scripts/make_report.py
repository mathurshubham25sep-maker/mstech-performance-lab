#!/usr/bin/env python3
"""Build a client-style HTML performance report from a JMeter run.

Usage:
  python3 scripts/make_report.py results/<run-folder> [--notes docs/notes.json] [--out docs/index.html]

Reads results.jtl (+ server_stats.csv if present). Every number on the page comes
from these files; the analyst's words (verdict, findings, environment) come from
the notes JSON.
"""
import argparse, csv, datetime, html, json, math, os, statistics as st
from collections import defaultdict

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def pct(v, p):
    return v[max(0, math.ceil(p / 100 * len(v)) - 1)] if v else 0


def fmt_int(n):
    return f"{n:,}"


def esc(s):
    return html.escape(str(s))


def load(run_dir):
    rows = list(csv.DictReader(open(os.path.join(run_dir, "results.jtl"), newline="", encoding="utf-8")))
    t0 = min(int(r["timeStamp"]) for r in rows)
    t1 = max(int(r["timeStamp"]) + int(r["elapsed"]) for r in rows)
    is_txn = lambda l: l.startswith(("WEB_", "API_"))
    samp = [r for r in rows if not is_txn(r["label"]) and not r["label"].startswith("HC_")]
    el = sorted(int(r["elapsed"]) for r in samp)
    sat = sum(1 for x in el if x <= 1000)
    tol = sum(1 for x in el if 1000 < x <= 3000)
    m = {
        "start": t0, "end": t1, "secs": (t1 - t0) / 1000,
        "requests": len(samp), "errors": sum(r["success"] != "true" for r in samp),
        "avg": st.mean(el), "p50": pct(el, 50), "p90": pct(el, 90), "p95": pct(el, 95),
        "p99": pct(el, 99), "max": el[-1], "apdex": (sat + tol / 2) / len(el),
        "users": max(int(r["allThreads"]) for r in rows),
    }
    m["rps"] = m["requests"] / m["secs"]
    # per transaction
    tx = defaultdict(list); txf = defaultdict(int)
    for r in rows:
        if is_txn(r["label"]):
            tx[r["label"]].append(int(r["elapsed"]))
            txf[r["label"]] += r["success"] != "true"
    m["txns"] = []
    for l in sorted(tx):
        v = sorted(tx[l])
        m["txns"].append({"name": l, "count": len(v), "err": 100 * txf[l] / len(v), "avg": st.mean(v),
                          "p90": pct(v, 90), "p95": pct(v, 95), "p99": pct(v, 99), "tps": len(v) / m["secs"]})
    # failures grouped
    fg = defaultdict(int)
    for r in samp:
        if r["success"] != "true":
            fg[(r["label"], r["responseCode"])] += 1
    m["failures"] = sorted(([k[0], k[1], n] for k, n in fg.items()), key=lambda x: -x[2])
    # 30 s time series
    B = 30000; bk = defaultdict(list)
    for r in samp:
        bk[(int(r["timeStamp"]) - t0) // B].append(r)
    last = max(bk)
    m["series"] = [{"t": k * 30, "rps": len(bk[k]) / 30, "p95": pct(sorted(int(r["elapsed"]) for r in bk[k]), 95),
                    "users": max(int(r["allThreads"]) for r in bk[k]),
                    "err": sum(r["success"] != "true" for r in bk[k])} for k in sorted(bk) if k != last]
    # server stats
    m["server"] = {}
    sp = os.path.join(run_dir, "server_stats.csv")
    if os.path.exists(sp):
        def mib(s):
            v = s.split("/")[0].strip(); n = float("".join(c for c in v if c in "0123456789."))
            return n * 1024 if "GiB" in v else (n / 1024 if "KiB" in v else n)
        d = defaultdict(list)
        for r in csv.DictReader(open(sp)):
            try:
                d[r["container"]].append((r["time"], float(r["cpu_percent"].rstrip("%")), mib(r["mem_usage"])))
            except (ValueError, KeyError):
                pass
        for c, v in d.items():
            cpu = [x[1] for x in v]; mem = [x[2] for x in v]
            hh, mm, ss = map(int, v[0][0].split(":"))
            base = hh * 3600 + mm * 60 + ss
            secs = []
            for x in v:
                h2, m2, s2 = map(int, x[0].split(":"))
                secs.append((h2 * 3600 + m2 * 60 + s2 - base) % 86400)
            m["server"][c] = {"cpu_avg": st.mean(cpu), "cpu_max": max(cpu), "mem_start": mem[0], "mem_end": mem[-1],
                              "mem_max": max(mem), "t": secs, "cpu": cpu, "mem": mem}
    return m


# ---------------- charts (inline SVG, one series, one axis each) ----------------
def nice_max(v):
    if v <= 0:
        return 1
    e = 10 ** math.floor(math.log10(v)); f = v / e
    for n in (1, 1.2, 1.6, 2, 2.4, 3, 4, 5, 6, 8, 10):
        if f <= n:
            return n * e
    return 10 * e


def line_chart(cid, title, unit, xs, ys, fmt="{:.0f}"):
    W, H, L, R, T, Bm = 520, 200, 44, 12, 14, 30
    ymax = nice_max(max(ys) * 1.05 if ys else 1)
    xmax = max(xs) if xs and max(xs) > 0 else 1
    X = lambda x: L + (W - L - R) * x / xmax
    Y = lambda y: T + (H - T - Bm) * (1 - y / ymax)
    grid = ""
    for i in range(5):
        yv = ymax * i / 4; yy = Y(yv)
        grid += (f'<line x1="{L}" x2="{W-R}" y1="{yy:.1f}" y2="{yy:.1f}" class="grid"/>'
                 f'<text x="{L-6}" y="{yy+4:.1f}" class="tick" text-anchor="end">{fmt.format(yv)}</text>')
    step = 60 if xmax <= 600 else 300 if xmax <= 3600 else 900
    xt = ""
    for s in range(0, int(xmax) + 1, step):
        xt += f'<text x="{X(s):.1f}" y="{H-10}" class="tick" text-anchor="middle">{s//60}m</text>'
    pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in zip(xs, ys))
    data = esc(json.dumps({"x": xs, "y": [round(y, 1) for y in ys], "unit": unit, "xmax": xmax, "ymax": ymax,
                           "L": L, "R": R, "T": T, "B": Bm, "W": W, "H": H}))
    return f'''<figure class="chart" id="{cid}">
  <figcaption>{esc(title)} <span class="unit">({esc(unit)})</span></figcaption>
  <div class="plot"><svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}" data-series="{data}">
    {grid}<line x1="{L}" x2="{W-R}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" class="axis"/>{xt}
    <polyline points="{pts}" class="line"/>
    <line class="cross" x1="0" x2="0" y1="{T}" y2="{H-Bm}" visibility="hidden"/>
    <circle class="dot" r="4" visibility="hidden"/>
    <rect x="{L}" y="{T}" width="{W-L-R}" height="{H-T-Bm}" class="hit"/>
  </svg><div class="tip" hidden></div></div>
</figure>'''


def build(m, notes):
    S = m["server"].get(notes.get("server_container", "jpetstore"), {})
    start = datetime.datetime.fromtimestamp(m["start"] / 1000, IST)
    end = datetime.datetime.fromtimestamp(m["end"] / 1000, IST)
    err_rate = 100 * m["errors"] / m["requests"]
    sla = notes.get("sla", {"p95_ms": 2000, "error_pct": 1.0, "txn_error_pct": 1.0})

    tiles = [
        ("Concurrent users", fmt_int(m["users"]), "peak virtual users"),
        ("Requests sent", fmt_int(m["requests"]), f"in {m['secs']/60:.0f} minutes"),
        ("95th percentile", f"{m['p95']} ms", "response time, all requests"),
        ("Error rate", f"{err_rate:.2f}%", f"{m['errors']} of {fmt_int(m['requests'])}"),
        ("Throughput", f"{m['rps']:.1f}/s", "requests per second"),
        ("Apdex", f"{m['apdex']:.2f}", "1.00 = all users satisfied"),
    ]
    tiles_html = "".join(f'<div class="tile"><div class="tl">{esc(a)}</div><div class="tv">{esc(b)}</div>'
                         f'<div class="ts">{esc(c)}</div></div>' for a, b, c in tiles)

    rows = ""
    for t in m["txns"]:
        ok = t["p95"] <= sla["p95_ms"] and t["err"] <= sla["txn_error_pct"]
        badge = ('<span class="st good">✓ Pass</span>' if ok else '<span class="st crit">✕ Fail</span>')
        rows += (f'<tr><td>{esc(t["name"])}</td><td>{fmt_int(t["count"])}</td><td>{t["err"]:.2f}%</td>'
                 f'<td>{t["avg"]:.0f}</td><td>{t["p90"]}</td><td>{t["p95"]}</td><td>{t["p99"]}</td>'
                 f'<td>{t["tps"]:.2f}</td><td>{badge}</td></tr>')

    fail_rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{n}</td></tr>" for a, b, n in m["failures"]) \
        or '<tr><td colspan="3">No failed requests</td></tr>'

    xs = [s["t"] for s in m["series"]]
    charts = [
        line_chart("c-users", "Active virtual users", "users", xs, [s["users"] for s in m["series"]]),
        line_chart("c-rps", "Throughput", "requests/s", xs, [s["rps"] for s in m["series"]], "{:.0f}"),
        line_chart("c-p95", "95th percentile response time", "ms", xs, [s["p95"] for s in m["series"]]),
    ]
    if S:
        charts.append(line_chart("c-cpu", f"{notes.get('server_label', 'App server')} CPU", "% of one core", S["t"], S["cpu"]))
        charts.append(line_chart("c-mem", f"{notes.get('server_label', 'App server')} memory", "MiB", S["t"], S["mem"]))

    def li(items):
        return "".join(f"<li>{i}</li>" for i in items)

    findings = ""
    for f in notes.get("findings", []):
        cls = {"High": "crit", "Medium": "serious", "Low": "warn", "Info": "info", "Fixed": "good"}.get(f["severity"], "info")
        icon = {"crit": "▲", "serious": "▲", "warn": "●", "info": "ℹ", "good": "✓"}[cls]
        findings += f'''<article class="finding">
  <header><span class="fid">{esc(f["id"])}</span><h3>{esc(f["title"])}</h3>
  <span class="st {cls}">{icon} {esc(f["severity"])}</span></header>
  <dl>{"".join(f"<dt>{esc(k)}</dt><dd>{v}</dd>" for k, v in f["details"])}</dl>
</article>'''

    server_rows = ""
    for c, v in sorted(m["server"].items()):
        server_rows += (f'<tr><td>{esc(c)}</td><td>{v["cpu_avg"]:.1f}%</td><td>{v["cpu_max"]:.1f}%</td>'
                        f'<td>{v["mem_start"]:.0f}</td><td>{v["mem_end"]:.0f}</td><td>{v["mem_max"]:.0f}</td></tr>')

    verdict_cls = notes.get("verdict_status", "warn")
    verdict_icon = {"good": "✓", "warn": "●", "crit": "✕"}[verdict_cls]

    return TEMPLATE.format(
        title=esc(notes["title"]), subtitle=esc(notes["subtitle"]),
        date=start.strftime("%d %b %Y"), window=f'{start.strftime("%H:%M:%S")} – {end.strftime("%H:%M:%S")} IST',
        test_id=esc(notes.get("test_id", "")), version=esc(notes.get("version", "1.0")),
        verdict=esc(notes["verdict"]), verdict_cls=verdict_cls, verdict_icon=verdict_icon,
        summary=notes["summary"], tiles=tiles_html, findings=findings, charts="".join(charts),
        txn_rows=rows, fail_rows=fail_rows, server_rows=server_rows,
        sla_rows="".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{c}</td></tr>" for a, b, c in notes["sla_table"]),
        workload=li(notes["workload"]), env=li(notes["environment"]), limits=li(notes["limitations"]),
        next=li(notes["next_steps"]), reproduce=esc(notes["reproduce"]), links=li(notes["links"]),
        p50=m["p50"], p90=m["p90"], p95=m["p95"], p99=m["p99"], pmax=m["max"], avg=f'{m["avg"]:.1f}',
    )


TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | M's-Tech</title>
<meta name="description" content="{subtitle}">
<style>
:root {{
  color-scheme: light;
  --page:#f9f9f9; --surface:#ffffff; --ink:#191919; --ink2:#666666; --grid:#e7e7e7; --axis:#c2c2c2;
  --border:rgba(11,11,11,0.10); --series:#257de0; --brand:#1b64be;
  --good:#0aac23; --good-ink:#006c10; --warn:#fbb315; --serious:#f18a59; --crit:#dc3c3d;
}}
@media (prefers-color-scheme: dark) {{
  :root {{ color-scheme: dark; --page:#0b0b0b; --surface:#191919; --ink:#efefef; --ink2:#9c9c9c; --grid:#303030;
    --axis:#474747; --border:rgba(255,255,255,0.10); --series:#338ced; --brand:#84b9f3; --good-ink:#53c556; }}
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--page); color:var(--ink); font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif; }}
.wrap {{ max-width:1040px; margin:0 auto; padding:32px 20px 64px; }}
header.top {{ display:flex; justify-content:space-between; gap:16px; flex-wrap:wrap; align-items:flex-start; margin-bottom:24px; }}
.brand {{ font-weight:700; color:var(--brand); letter-spacing:.02em; }}
h1 {{ font-size:28px; line-height:1.2; margin:6px 0 4px; }}
.sub {{ color:var(--ink2); margin:0; }}
.meta {{ font-size:13px; color:var(--ink2); text-align:right; }}
.meta b {{ color:var(--ink); font-weight:600; }}
section {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:24px; margin:16px 0; }}
h2 {{ font-size:19px; margin:0 0 14px; }}
h3 {{ font-size:16px; margin:0; }}
.verdict {{ display:flex; gap:12px; align-items:center; font-weight:600; font-size:17px; }}
.tiles {{ display:grid; grid-template-columns:repeat(3,1fr); gap:12px; margin-top:18px; }}
@media (max-width:640px) {{ .tiles {{ grid-template-columns:repeat(2,1fr); }} }}
.tile {{ border:1px solid var(--border); border-radius:10px; padding:14px; }}
.tl {{ font-size:13px; color:var(--ink2); }}
.tv {{ font-size:26px; font-weight:700; margin:2px 0; }}
.ts {{ font-size:12px; color:var(--ink2); }}
.st {{ display:inline-flex; align-items:center; gap:6px; font-size:12px; font-weight:600; padding:3px 9px; border-radius:999px; white-space:nowrap; color:#fff; }}
.st.good {{ background:var(--good); }} .st.crit {{ background:var(--crit); }}
.st.serious {{ background:var(--serious); color:#0b0b0b; }} .st.warn {{ background:var(--warn); color:#0b0b0b; }}
.st.info {{ background:var(--axis); color:var(--ink); }}
.finding {{ border:1px solid var(--border); border-radius:10px; padding:16px; margin:12px 0; }}
.finding header {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-bottom:8px; }}
.fid {{ font:600 12px ui-monospace,Menlo,monospace; color:var(--ink2); }}
.finding h3 {{ flex:1; min-width:200px; }}
dl {{ display:grid; grid-template-columns:150px 1fr; gap:6px 14px; margin:0; font-size:14px; }}
dt {{ color:var(--ink2); }} dd {{ margin:0; }}
@media (max-width:640px) {{ dl {{ grid-template-columns:1fr; }} dt {{ margin-top:6px; }} .meta {{ text-align:left; }} }}
.charts {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:16px; }}
.chart {{ margin:0; }}
figcaption {{ font-weight:600; font-size:14px; margin-bottom:4px; }}
.unit {{ color:var(--ink2); font-weight:400; }}
.plot {{ position:relative; }}
svg {{ width:100%; height:auto; display:block; }}
.grid {{ stroke:var(--grid); stroke-width:1; }} .axis {{ stroke:var(--axis); stroke-width:1; }}
.tick {{ fill:var(--ink2); font-size:11px; font-variant-numeric:tabular-nums; }}
.line {{ fill:none; stroke:var(--series); stroke-width:2; stroke-linejoin:round; stroke-linecap:round; }}
.cross {{ stroke:var(--axis); stroke-width:1; }}
.dot {{ fill:var(--series); stroke:var(--surface); stroke-width:2; }}
.hit {{ fill:transparent; cursor:crosshair; }}
.tip {{ position:absolute; pointer-events:none; background:var(--surface); border:1px solid var(--border);
  border-radius:8px; padding:6px 9px; font-size:12px; box-shadow:0 2px 8px rgba(0,0,0,.12); white-space:nowrap; }}
table {{ width:100%; border-collapse:collapse; font-size:14px; }}
th, td {{ text-align:left; padding:8px 10px; border-bottom:1px solid var(--grid); }}
th {{ color:var(--ink2); font-weight:600; font-size:12px; text-transform:uppercase; letter-spacing:.03em; }}
td:not(:first-child), th:not(:first-child) {{ font-variant-numeric:tabular-nums; }}
.scroll {{ overflow-x:auto; }}
ul {{ margin:0; padding-left:20px; }} li {{ margin:4px 0; }}
code, pre {{ font-family:ui-monospace,Menlo,monospace; font-size:13px; }}
pre {{ background:var(--page); border:1px solid var(--border); border-radius:8px; padding:12px; overflow-x:auto; }}
.two {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:24px; }}
.note {{ font-size:13px; color:var(--ink2); }}
a {{ color:var(--brand); }}
footer {{ text-align:center; color:var(--ink2); font-size:13px; margin-top:28px; }}
@media print {{ body {{ background:#fff; }} section {{ break-inside:avoid; }} }}
</style>
</head>
<body>
<div class="wrap">
<header class="top">
  <div>
    <div class="brand">M's-Tech · Mathur's Technologies</div>
    <h1>{title}</h1>
    <p class="sub">{subtitle}</p>
  </div>
  <div class="meta">
    <div>Test date: <b>{date}</b></div>
    <div>Window: <b>{window}</b></div>
    <div>Test ID: <b>{test_id}</b> · v{version}</div>
    <div>Tool: <b>Apache JMeter 5.6.3 (non-GUI)</b></div>
  </div>
</header>

<section>
  <div class="verdict"><span class="st {verdict_cls}">{verdict_icon} Result</span><span>{verdict}</span></div>
  <div class="tiles">{tiles}</div>
</section>

<section>
  <h2>Executive summary</h2>
  {summary}
</section>

<section>
  <h2>Findings</h2>
  {findings}
</section>

<section>
  <h2>How the system behaved over time</h2>
  <p class="note">30-second intervals. Hover a chart to read exact values. Each chart has its own scale.</p>
  <div class="charts">{charts}</div>
</section>

<section>
  <h2>Results by business transaction</h2>
  <p class="note">Times in milliseconds. A transaction passes when its p95 and its error rate are both within the SLA.</p>
  <div class="scroll"><table>
    <thead><tr><th>Transaction</th><th>Count</th><th>Errors</th><th>Avg</th><th>p90</th><th>p95</th><th>p99</th><th>Per sec</th><th>SLA</th></tr></thead>
    <tbody>{txn_rows}</tbody>
  </table></div>
  <p class="note">All requests together: average {avg} ms · median {p50} ms · p90 {p90} ms · p95 {p95} ms · p99 {p99} ms · slowest {pmax} ms.</p>
</section>

<section class="two">
  <div>
    <h2>SLA criteria</h2>
    <table><thead><tr><th>Check</th><th>Target</th><th>Result</th></tr></thead><tbody>{sla_rows}</tbody></table>
  </div>
  <div>
    <h2>Failed requests</h2>
    <table><thead><tr><th>Request</th><th>HTTP code</th><th>Count</th></tr></thead><tbody>{fail_rows}</tbody></table>
  </div>
</section>

<section>
  <h2>Server resources (Docker containers)</h2>
  <p class="note">Sampled every 5 seconds with <code>docker stats</code>. CPU is a percentage of one core. Memory in MiB.</p>
  <div class="scroll"><table>
    <thead><tr><th>Container</th><th>CPU avg</th><th>CPU peak</th><th>Mem start</th><th>Mem end</th><th>Mem peak</th></tr></thead>
    <tbody>{server_rows}</tbody>
  </table></div>
</section>

<section class="two">
  <div><h2>Workload model</h2><ul>{workload}</ul></div>
  <div><h2>Test environment</h2><ul>{env}</ul></div>
</section>

<section class="two">
  <div><h2>Limitations</h2><ul>{limits}</ul></div>
  <div><h2>Recommended next steps</h2><ul>{next}</ul></div>
</section>

<section>
  <h2>Reproduce this test</h2>
  <pre>{reproduce}</pre>
  <ul>{links}</ul>
</section>

<footer>
  Prepared by M's-Tech (Mathur's Technologies), Jaipur · <a href="https://mathurstech.com">mathurstech.com</a> · founder@mathurstech.com<br>
  JPetStore and Restful-Booker are open-source demo applications. All test data is fictional.
</footer>
</div>
<script>
document.querySelectorAll('svg[data-series]').forEach(function (svg) {{
  var d = JSON.parse(svg.getAttribute('data-series'));
  var tip = svg.parentNode.querySelector('.tip'), cross = svg.querySelector('.cross'), dot = svg.querySelector('.dot');
  var pw = d.W - d.L - d.R, ph = d.H - d.T - d.B;
  function X(x) {{ return d.L + pw * x / d.xmax; }}
  function Y(y) {{ return d.T + ph * (1 - y / d.ymax); }}
  function show(evt) {{
    var r = svg.getBoundingClientRect(), sx = (evt.clientX - r.left) * d.W / r.width;
    var best = 0, bd = 1e9;
    for (var i = 0; i < d.x.length; i++) {{ var dd = Math.abs(X(d.x[i]) - sx); if (dd < bd) {{ bd = dd; best = i; }} }}
    var px = X(d.x[best]), py = Y(d.y[best]);
    cross.setAttribute('x1', px); cross.setAttribute('x2', px); cross.setAttribute('visibility', 'visible');
    dot.setAttribute('cx', px); dot.setAttribute('cy', py); dot.setAttribute('visibility', 'visible');
    var t = d.x[best], mm = Math.floor(t / 60), ss = ('0' + Math.round(t % 60)).slice(-2);
    tip.textContent = mm + ':' + ss + ' → ' + d.y[best] + ' ' + d.unit;
    tip.hidden = false;
    var left = px * r.width / d.W + 10; if (left > r.width - 140) left -= 160;
    tip.style.left = left + 'px'; tip.style.top = (py * r.height / d.H - 34) + 'px';
  }}
  function hide() {{ tip.hidden = true; cross.setAttribute('visibility', 'hidden'); dot.setAttribute('visibility', 'hidden'); }}
  var hit = svg.querySelector('.hit');
  hit.addEventListener('mousemove', show); hit.addEventListener('mouseleave', hide);
  hit.addEventListener('touchstart', function (e) {{ show(e.touches[0]); }}, {{passive: true}});
}});
</script>
</body>
</html>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--notes", default="docs/notes.json")
    ap.add_argument("--out", default="docs/index.html")
    a = ap.parse_args()
    m = load(a.run_dir)
    notes = json.load(open(a.notes, encoding="utf-8"))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    open(a.out, "w", encoding="utf-8").write(build(m, notes))
    print("Report written:", a.out)


if __name__ == "__main__":
    main()
