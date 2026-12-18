"""Parse Stromnetz Berlin 15-minute publication files into one table.

Usage: python3 -I parse_stromnetz.py <data_dir> <out_dir>

Every yearly CSV holds one value per 15-minute interval (kW, average power),
labelled with the interval END in local time (Europe/Berlin, with DST).
Timestamps are assigned by position (row i = i-th interval of the year),
because some files have broken labels (e.g. all 2025 files: 96 rows labelled
"#BEZUG!" on 1 May, after which every label lags one day). Row counts are
checked against the expected number of intervals; mismatches are reported.

Output: <out_dir>/series.pkl  (DataFrame, index = UTC interval start, kW)
        <out_dir>/parse_report.csv (one line per file, with checks)
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

ROW = re.compile(r"^([^;]*);([^;]*);\s*(-?[\d.,]+)\s*;*\s*$")
LEVELS = {
    "hochspannung-mittelspannung": "hs_ms",
    "mittelspannung-niederspannung": "ms_ns",
    "hochspannung": "hs",
    "mittelspannung": "ms",
    "niederspannung": "ns",
}


def classify(name: str):
    """Return (series, year) for a file name, or None to skip."""
    n = name.lower()
    m = re.search(r"(20\d\d)", n)
    if not m or not n.endswith(".csv"):
        return None
    year = int(m.group(1))
    if n.startswith("jahreshoechstlast"):
        for key, short in LEVELS.items():
            if n.endswith(f"-{key}.csv"):
                return f"last_{short}", year
        return "netzlast", year
    if n.startswith("summenlast-nicht-leistungsgemessene"):
        return "slp_ist", year
    if n.startswith("summenlast-fahrplanprognose"):
        return "slp_prognose", year
    if n.startswith("differenzbilanzierung"):
        return "differenz", year
    if n.startswith("summe-einspeisungen"):
        for key, short in LEVELS.items():
            if f"-{key}-" in n:
                return f"einsp_{short}", year
    if "netzverluste" in n:
        return "verluste", year
    return None


def to_number(s: str) -> float:
    s = s.strip()
    if "," in s:  # decimal comma, dots are thousands separators
        return float(s.replace(".", "").replace(",", "."))
    return float(s.replace(".", ""))  # dots are thousands separators


def header_value(lines, label):
    for ln in lines[:12]:
        if ln.lower().startswith(label.lower()):
            parts = [p for p in ln.split(";") if p.strip()]
            if len(parts) >= 2:
                try:
                    return to_number(parts[-1])
                except ValueError:
                    return np.nan
    return np.nan


def year_index(year: int) -> pd.DatetimeIndex:
    start = pd.Timestamp(f"{year}-01-01 00:00", tz="Europe/Berlin")
    end = pd.Timestamp(f"{year + 1}-01-01 00:00", tz="Europe/Berlin")
    return pd.date_range(start.tz_convert("UTC"), end.tz_convert("UTC"),
                         freq="15min", inclusive="left")


series = {}
report = []
for path in sorted(DATA.glob("*.csv")):
    cls = classify(path.name)
    if cls is None:
        continue
    name, year = cls
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    lines = text.splitlines()
    vals, labels = [], []
    started = False
    for ln in lines:
        if ln.lower().startswith("datum"):
            started = True
            continue
        if not started:
            continue
        m = ROW.match(ln)
        if m:
            vals.append(to_number(m.group(3)))
            labels.append(m.group(1).strip())
    idx = year_index(year)
    broken = sum(1 for lab in labels if not re.match(r"\d{2}\.\d{2}\.\d{4}", lab))
    ok = len(vals) == len(idx)
    energy_kwh = float(np.sum(vals)) * 0.25
    hdr_energy = header_value(lines, "Arbeit")
    hdr_max = header_value(lines, "Max")
    report.append(dict(file=path.name, series=name, year=year, rows=len(vals),
                       expected=len(idx), ok=ok, broken_labels=broken,
                       first_label=labels[0] if labels else "",
                       last_label=labels[-1] if labels else "",
                       energy_kwh=energy_kwh, header_energy_kwh=hdr_energy,
                       energy_ratio=energy_kwh / hdr_energy if hdr_energy else np.nan,
                       max_kw=max(vals) if vals else np.nan, header_max_kw=hdr_max))
    if not ok:
        continue
    s = pd.Series(vals, index=idx, dtype="float64")
    key = name
    if key in series:
        series[key] = pd.concat([series[key], s])
    else:
        series[key] = s

df = pd.DataFrame({k: v[~v.index.duplicated(keep="first")] for k, v in series.items()})
df = df.sort_index()
df.to_pickle(OUT / "series.pkl")
rep = pd.DataFrame(report)
rep.to_csv(OUT / "parse_report.csv", index=False)

pd.set_option("display.width", 220)
print(rep[["file", "series", "year", "rows", "expected", "ok", "broken_labels",
           "energy_ratio", "max_kw", "header_max_kw"]].to_string(index=False))
print()
print("coverage per series:")
for c in df.columns:
    s = df[c].dropna()
    print(f"  {c:14s} {s.index.min()} -> {s.index.max()}  n={len(s)}")
