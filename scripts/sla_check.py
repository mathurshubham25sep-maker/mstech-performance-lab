#!/usr/bin/env python3
"""Read a JMeter .jtl (CSV) file, print a per-transaction summary and check SLAs.

Exit code 1 if any SLA fails, so CI can mark the build red.
Usage: python3 scripts/sla_check.py results.jtl [--max-error 1.0] [--p95 2000]
"""
import argparse
import csv
import math
import sys
from collections import defaultdict


def pct(sorted_vals, p):
    if not sorted_vals:
        return 0
    k = max(0, math.ceil(p / 100 * len(sorted_vals)) - 1)
    return sorted_vals[k]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jtl")
    ap.add_argument("--max-error", type=float, default=1.0, help="max error %% overall")
    ap.add_argument("--p95", type=int, default=2000, help="max p95 ms for each transaction (WEB_/API_)")
    ap.add_argument("--max-txn-error", type=float, default=1.0, help="max error %% for each transaction")
    a = ap.parse_args()

    rows = defaultdict(list)
    fails = defaultdict(int)
    t_min, t_max = None, None
    with open(a.jtl, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            label = r["label"]
            ts, el = int(r["timeStamp"]), int(r["elapsed"])
            rows[label].append(el)
            if r["success"].lower() != "true":
                fails[label] += 1
            t_min = ts if t_min is None else min(t_min, ts)
            t_max = ts + el if t_max is None else max(t_max, ts + el)

    if not rows:
        print("No samples found.")
        return 1

    secs = max(1, (t_max - t_min) / 1000)
    txns = sorted(l for l in rows if l.startswith(("WEB_", "API_")))
    print(f"\nTest length: {secs/60:.1f} min\n")
    print(f"{'Transaction':32} {'Count':>7} {'Err%':>6} {'Avg':>7} {'p90':>7} {'p95':>7} {'p99':>7} {'TPS':>6}  SLA")
    failed = []
    for l in txns:
        v = sorted(rows[l])
        err = 100 * fails[l] / len(v)
        p95 = pct(v, 95)
        ok_time = p95 <= a.p95
        ok_err = err <= a.max_txn_error
        ok = ok_time and ok_err
        if not ok_time:
            failed.append(f"{l} p95 {p95} ms > {a.p95} ms")
        if not ok_err:
            failed.append(f"{l} error {err:.2f}% > {a.max_txn_error}%")
        print(f"{l:32} {len(v):7} {err:6.2f} {sum(v)/len(v):7.0f} {pct(v,90):7} {p95:7} {pct(v,99):7} "
              f"{len(v)/secs:6.2f}  {'PASS' if ok else 'FAIL'}")

    total = sum(len(v) for l, v in rows.items() if not l.startswith(("WEB_", "API_")))
    total_fail = sum(n for l, n in fails.items() if not l.startswith(("WEB_", "API_")))
    err_all = 100 * total_fail / max(1, total)
    print(f"\nAll requests: {total}  errors: {total_fail} ({err_all:.2f}%)  throughput: {total/secs:.2f} req/s")
    if err_all > a.max_error:
        failed.append(f"error rate {err_all:.2f}% > {a.max_error}%")

    if failed:
        print("\nSLA FAILED:\n  - " + "\n  - ".join(failed))
        return 1
    print("\nSLA PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
