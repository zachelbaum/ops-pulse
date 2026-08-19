"""ops-pulse — a weekly exception brief for multi-site operations.

Usage:
    python -m ops_pulse samples/daily-metrics.csv --config config.example.json [--out brief.md]

Not a dashboard. Dashboards get opened for two weeks and then die; what
operators actually read is a short brief that leads with what changed and
what needs attention. So the report is exception-first:

  1. 🚨 Exceptions   — metric moves beyond configured thresholds, worst first
  2. 📉 Site scoreboard — this week vs last week, per site
  3. 📋 Fleet totals

Input is a CSV of daily per-site metrics (export it from any POS/back-office
system). Zero dependencies — Python stdlib only.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from datetime import date, timedelta


def load_rows(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def week_slices(rows: list[dict], date_field: str) -> tuple[list[dict], list[dict]]:
    """Split into (this_week, last_week) — the 7 and 7 days before the max date."""
    last_day = max(date.fromisoformat(r[date_field]) for r in rows)
    this_start = last_day - timedelta(days=6)
    prev_start = this_start - timedelta(days=7)
    cur, prev = [], []
    for r in rows:
        d = date.fromisoformat(r[date_field])
        if d >= this_start:
            cur.append(r)
        elif d >= prev_start:
            prev.append(r)
    return cur, prev


def aggregate(rows: list[dict], site_field: str, metrics: dict) -> dict[str, dict[str, float]]:
    """site -> metric -> aggregated value (sum or mean per config)."""
    acc: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        for m in metrics:
            try:
                acc[r[site_field]][m].append(float(r[m]))
            except (ValueError, KeyError):
                continue  # blank/malformed cells are skipped, not zero-filled
    out: dict[str, dict[str, float]] = {}
    for site, series in acc.items():
        out[site] = {}
        for m, vals in series.items():
            if not vals:
                continue
            out[site][m] = (sum(vals) / len(vals)) if metrics[m].get("agg") == "mean" else sum(vals)
    return out


def pct(new: float, old: float) -> float | None:
    return None if old == 0 else (new - old) / old * 100


def main() -> None:
    ap = argparse.ArgumentParser(prog="ops-pulse")
    ap.add_argument("csv_path")
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = json.load(f)
    metrics: dict = cfg["metrics"]
    site_f, date_f = cfg.get("site_field", "site"), cfg.get("date_field", "date")

    rows = load_rows(args.csv_path)
    cur_rows, prev_rows = week_slices(rows, date_f)
    cur, prev = aggregate(cur_rows, site_f, metrics), aggregate(prev_rows, site_f, metrics)

    # --- exceptions ---------------------------------------------------------
    exceptions: list[tuple[float, str]] = []
    for site in sorted(cur):
        for m, mcfg in metrics.items():
            c, p = cur[site].get(m), prev.get(site, {}).get(m)
            if c is None or p is None:
                continue
            delta = pct(c, p)
            if delta is None:
                continue
            threshold = mcfg.get("alert_pct", 15)
            if abs(delta) >= threshold:
                arrow = "▲" if delta > 0 else "▼"
                sev = abs(delta)
                exceptions.append((sev, (
                    f"**{site}** · {mcfg['label']} {arrow} **{delta:+.0f}%** WoW "
                    f"({c:,.0f} vs {p:,.0f}{mcfg.get('unit','')}) — threshold ±{threshold}%"
                )))
    exceptions.sort(reverse=True)

    # --- render -------------------------------------------------------------
    last_day = max(date.fromisoformat(r[date_f]) for r in rows)
    out = [f"# Weekly ops brief — week ending {last_day.isoformat()}",
           f"*{len(cur)} sites reporting · vs prior 7 days · generated from {args.csv_path}*", ""]

    out.append(f"## 🚨 Needs attention ({len(exceptions)})")
    out += ["- " + text for _, text in exceptions] or ["*no metric moved beyond its threshold — a quiet week, stated explicitly*"]
    out.append("")

    out.append("## 📉 Site scoreboard (this week, WoW change)")
    header = "| Site | " + " | ".join(m["label"] for m in metrics.values()) + " |"
    out += [header, "|" + "---|" * (len(metrics) + 1)]
    for site in sorted(cur):
        cells = []
        for m in metrics:
            c, p = cur[site].get(m), prev.get(site, {}).get(m)
            d = pct(c, p) if (c is not None and p is not None) else None
            cells.append(f"{c:,.0f} ({d:+.0f}%)" if d is not None else (f"{c:,.0f}" if c is not None else "—"))
        out.append(f"| {site} | " + " | ".join(cells) + " |")
    out.append("")

    out.append("## 📋 Fleet totals")
    for m, mcfg in metrics.items():
        if mcfg.get("agg") == "mean":
            continue
        tc = sum(v.get(m, 0) for v in cur.values())
        tp = sum(v.get(m, 0) for v in prev.values())
        d = pct(tc, tp)
        out.append(f"- {mcfg['label']}: **{tc:,.0f}**{mcfg.get('unit','')} ({d:+.1f}% WoW)" if d is not None
                   else f"- {mcfg['label']}: **{tc:,.0f}**{mcfg.get('unit','')}")

    report = "\n".join(out) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"wrote {args.out} · {len(exceptions)} exceptions flagged")
    else:
        print(report)


if __name__ == "__main__":
    main()
