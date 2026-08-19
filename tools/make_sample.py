"""Generate the deterministic sample dataset (fixed seed, fictional sites).

8 sites x 28 days of daily metrics for a fuel + convenience + car wash
operation. Two anomalies are planted on purpose so the brief has something
real to catch:
  - SITE-05: car wash goes down for the final 5 days (counts collapse)
  - SITE-02: fuel margin erodes through the final week
"""

import csv
import random
from datetime import date, timedelta

random.seed(1187)

SITES = {
    "SITE-01": 1.00, "SITE-02": 1.35, "SITE-03": 0.80, "SITE-04": 1.10,
    "SITE-05": 0.95, "SITE-06": 1.50, "SITE-07": 0.70, "SITE-08": 1.20,
}
END = date(2026, 8, 16)
DAYS = 28

with open("samples/daily-metrics.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date", "site", "fuel_gallons", "fuel_margin_cpg",
                "store_sales", "store_txns", "wash_count"])
    for d in range(DAYS):
        day = END - timedelta(days=DAYS - 1 - d)
        weekend = 1.18 if day.weekday() >= 5 else 1.0
        for site, scale in SITES.items():
            gallons = 2600 * scale * weekend * random.uniform(0.9, 1.1)
            margin = random.uniform(31, 39)
            if site == "SITE-02" and d >= 21:          # planted: margin erosion
                margin -= (d - 20) * 2.4
            store = 3400 * scale * weekend * random.uniform(0.88, 1.12)
            txns = store / random.uniform(7.2, 8.4)
            wash = 88 * scale * weekend * random.uniform(0.8, 1.2)
            if site == "SITE-05" and d >= 23:          # planted: wash down
                wash = random.uniform(0, 4)
            w.writerow([day.isoformat(), site, round(gallons), round(margin, 1),
                        round(store, 2), round(txns), round(wash)])
print("wrote samples/daily-metrics.csv")
