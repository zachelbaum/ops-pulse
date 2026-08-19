# ops-pulse

A weekly exception brief for multi-site operations. Daily per-site metrics in (a CSV export from any POS or back-office system), a short brief out that leads with **what changed and needs attention** — not a wall of charts.

**Zero dependencies.** Python 3.10+ standard library only.

```bash
python -m ops_pulse samples/daily-metrics.csv --config config.example.json
```

```
## 🚨 Needs attention (2)
- SITE-05 · Washes ▼ -74% WoW (156 vs 604) — threshold ±20%
- SITE-02 · Margin ¢/gal ▼ -28% WoW (25 vs 35) — threshold ±12%
```

Full sample output: [samples/weekly-brief.md](samples/weekly-brief.md), generated from the committed fictional dataset (8 fuel/convenience/car-wash sites × 28 days). The dataset has two anomalies planted on purpose — a car wash going down and a fuel-margin erosion — and the brief catches exactly those two and nothing else. That precision is the product: an alert feed with false positives stops being read within a month.

## Why a brief and not a dashboard

Dashboards get opened for two weeks and then die. What a multi-site operator actually reads, week after week, is a short exception-first brief in their inbox: worst deviation first, scoreboard second, fleet totals last. Markdown output renders everywhere — email, Slack, GitHub — and drops into any scheduler or workflow tool as one command.

A quiet week says so explicitly ("no metric moved beyond its threshold") — silence and success are never left ambiguous.

## Configuring it for your operation

`config.example.json` maps CSV columns to metrics. Each metric gets a label, an alert threshold (% week-over-week move), and an aggregation (`sum` by default, `"agg": "mean"` for rates like margin):

```json
"fuel_margin_cpg": {"label": "Margin ¢/gal", "alert_pct": 12, "agg": "mean"}
```

Different business, different columns — restaurants (covers, food cost %), retail (units, returns), field services (jobs closed, callbacks). The machinery is identical; only the config changes. Blank or malformed cells are skipped, never silently zero-filled into a fake trend.

## Built by

[Elbaum Solutions](https://elbaumsolutions.com) — custom AI back-office systems for construction, real estate, field-service, and multi-site retail businesses. This is a small, self-contained cut of the ops-reporting layer used in production client systems.
