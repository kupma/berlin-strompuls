"""Label-free art version of the load carpet for a poster.

Usage: python3 -I poster_art.py <work_dir> <out_png>
18 stacked bands (2008 top -> 2025 bottom); each band: x = day of year,
y = time of day (midnight at the bottom), colour = load. No text.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image

WORK, OUT = Path(sys.argv[1]), Path(sys.argv[2])
W, BAND, GAP = 2400, 120, 12

s = pd.read_pickle(WORK / "gesamtlast_2008_2025.pkl").tz_convert("Europe/Berlin")
f = pd.DataFrame({"mw": s.values / 1000.0}, index=s.index)
f["date"] = f.index.date
f["slot"] = f.index.hour * 4 + f.index.minute // 15
f["year"] = f.index.year

ramp = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
cmap = LinearSegmentedColormap.from_list("seq_blue", ramp)
lo, hi = np.nanpercentile(f["mw"], [1, 99.5])

years = sorted(f["year"].unique())
canvas = Image.new("RGB", (W, len(years) * BAND + (len(years) - 1) * GAP), "white")
for i, y in enumerate(years):
    m = f[f["year"] == y].pivot_table(index="slot", columns="date", values="mw", aggfunc="mean")
    m = m.reindex(range(96)).interpolate(limit=4, limit_direction="both").values[::-1]  # midnight at bottom
    rgb = (cmap(np.clip((m - lo) / (hi - lo), 0, 1))[..., :3] * 255).astype(np.uint8)
    band = Image.fromarray(rgb).resize((W, BAND), Image.BICUBIC)
    canvas.paste(band, (0, i * (BAND + GAP)))
canvas.save(OUT)
print(OUT, canvas.size)
