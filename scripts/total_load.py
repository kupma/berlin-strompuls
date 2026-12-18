"""Build one continuous total-load series for Berlin, 2008-2025.

Usage: python3 -I total_load.py <data_dir> <work_dir>

2008-2020: 'Netzlast' sheets of historie-jahreshoechstlast-netzlast-berlin.xlsx
(the same file daten.berlin.de lists as "Historie 2008-2020 - Jahreshöchstlast
der Netzlast"). From 2021 Stromnetz Berlin publishes only per-voltage-level
curves, so the script tests in 2020 (where both exist) which combination of
level load and feed-ins reproduces the total, and uses it for 2021-2025.
"""
import sys
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

DATA, WORK = Path(sys.argv[1]), Path(sys.argv[2])
df = pd.read_pickle(WORK / "series.pkl")


def year_index(year):
    s = pd.Timestamp(f"{year}-01-01", tz="Europe/Berlin").tz_convert("UTC")
    e = pd.Timestamp(f"{year + 1}-01-01", tz="Europe/Berlin").tz_convert("UTC")
    return pd.date_range(s, e, freq="15min", inclusive="left")


wb = openpyxl.load_workbook(DATA / "historie-jahreshoechstlast-netzlast-berlin.xlsx",
                            read_only=True, data_only=True)
parts = []
for sheet in wb.sheetnames:
    year = int(sheet)
    vals, started = [], False
    for row in wb[sheet].iter_rows(values_only=True):
        if not started:
            started = row and isinstance(row[0], str) and row[0].strip().lower() == "datum"
            continue
        if row is None or len(row) < 3 or row[2] is None:
            continue
        try:
            vals.append(float(row[2]))
        except (TypeError, ValueError):
            pass
    idx = year_index(year)
    print(f"  sheet {year}: {len(vals)} values, expected {len(idx)}")
    if len(vals) == len(idx):
        parts.append(pd.Series(vals, index=idx))
wb.close()
hist = pd.concat(parts).sort_index()

# cross-check against the yearly CSVs (2011-2019)
both = pd.concat([hist.rename("xlsx"), df["netzlast"].rename("csv")], axis=1).dropna()
diff = (both["xlsx"] - both["csv"]).abs()
print(f"xlsx vs csv 2011-2019: n={len(both)}, max abs diff={diff.max():.1f} kW, "
      f"mean={diff.mean():.2f} kW")

# which combination reproduces the 2020 total?
y20 = slice("2019-12-31 23:00", "2020-12-31 22:45")
tot = hist.loc[y20]
cand = {
    "last_hs": df["last_hs"],
    "last_hs + einsp_ms + einsp_ns": df["last_hs"] + df["einsp_ms"] + df["einsp_ns"],
    "last_hs + einsp_ns": df["last_hs"] + df["einsp_ns"],
    "last_hs + einsp_ms": df["last_hs"] + df["einsp_ms"],
    "last_hs + einsp_hs?": df["last_hs"] + df["einsp_hs"],
}
print("\n2020 check (total from xlsx minus candidate), kW:")
for name, c in cand.items():
    if c is None:
        continue
    r = (tot - c.loc[y20]).dropna()
    print(f"  {name:32s} mean {r.mean():10.1f}  std {r.std():9.1f}  "
          f"p01 {r.quantile(.01):10.1f}  p99 {r.quantile(.99):10.1f}")
print(f"  energy 2020 total {tot.sum()*0.25/1e9:.3f} TWh, "
      f"hs {df['last_hs'].loc[y20].sum()*0.25/1e9:.3f} TWh, "
      f"einsp_ms {df['einsp_ms'].loc[y20].sum()*0.25/1e9:.3f} TWh, "
      f"einsp_ns {df['einsp_ns'].loc[y20].sum()*0.25/1e9:.3f} TWh, "
      f"einsp_hs {df['einsp_hs'].loc[y20].sum()*0.25/1e9:.3f} TWh")
hist.to_pickle(WORK / "netzlast_2008_2020.pkl")
