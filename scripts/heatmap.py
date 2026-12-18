"""First look: Berlin's total grid load 2008-2025 as one carpet plot per year,
plus a few numbers on the midday solar dip.

Usage: python3 -I heatmap.py <work_dir> <out_png>
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd

WORK, OUT = Path(sys.argv[1]), Path(sys.argv[2])
df = pd.read_pickle(WORK / "series.pkl")
hist = pd.read_pickle(WORK / "netzlast_2008_2020.pkl")

# total load: published 'Netzlast' to 2020; from 2021 = HS level + MS feed-in + LV
# feed-in, the combination that reproduces the 2020 total to within ~1 kW.
recon = (df["last_hs"] + df["einsp_ms"] + df["einsp_ns"]).loc["2020-12-31 23:00":]
total = pd.concat([hist, recon]).sort_index()
total = total[~total.index.duplicated()]
total.to_pickle(WORK / "gesamtlast_2008_2025.pkl")

loc = total.tz_convert("Europe/Berlin")
frame = pd.DataFrame({"mw": loc.values / 1000.0}, index=loc.index)
frame["date"] = frame.index.date
frame["slot"] = frame.index.hour * 4 + frame.index.minute // 15
frame["year"] = frame.index.year

# ---- numbers -------------------------------------------------------------
annual = frame.groupby("year")["mw"].sum() * 0.25 / 1e6  # TWh
print("annual consumption incl. losses (TWh):")
print("  " + "  ".join(f"{y}:{v:.2f}" for y, v in annual.items()))

summer = frame[(frame.index.month.isin([6, 7, 8])) & (frame.index.dayofweek < 5)]
mid = summer[(summer["slot"] >= 44) & (summer["slot"] < 56)].groupby("year")["mw"].mean()   # 11-14h
morn = summer[(summer["slot"] >= 28) & (summer["slot"] < 36)].groupby("year")["mw"].mean()  # 7-9h
eve = summer[(summer["slot"] >= 76) & (summer["slot"] < 84)].groupby("year")["mw"].mean()   # 19-21h
print("summer weekdays, mean MW  (11-14h | 7-9h | 19-21h | midday minus evening):")
for y in mid.index:
    print(f"  {y}: {mid[y]:7.0f} | {morn[y]:7.0f} | {eve[y]:7.0f} | {mid[y]-eve[y]:+6.0f}")

# ---- carpet plot ---------------------------------------------------------
ramp = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
cmap = LinearSegmentedColormap.from_list("seq_blue", ramp)
vmin, vmax = np.nanpercentile(frame["mw"], [0.5, 99.5])

years = sorted(frame["year"].unique())
fig, axes = plt.subplots(len(years), 1, figsize=(11, 0.62 * len(years) + 1.6), sharex=True)
for ax, y in zip(axes, years):
    sub = frame[frame["year"] == y]
    mat = sub.pivot_table(index="slot", columns="date", values="mw", aggfunc="mean")
    mat = mat.reindex(range(96)).interpolate(limit=4, limit_direction="both")
    ax.imshow(mat.values, aspect="auto", origin="lower", cmap=cmap, vmin=vmin, vmax=vmax,
              extent=[0, mat.shape[1], 0, 24], interpolation="nearest")
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0)
    ax.set_ylabel(str(y), rotation=0, ha="right", va="center", fontsize=9, color="#191919")
    for s in ax.spines.values():
        s.set_visible(False)
month_starts = pd.date_range("2025-01-01", periods=12, freq="MS").dayofyear - 1
axes[-1].set_xticks(month_starts)
axes[-1].set_xticklabels(["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug",
                          "Sep", "Okt", "Nov", "Dez"], fontsize=9, color="#666666")
axes[-1].tick_params(axis="x", length=0)
fig.suptitle("Berlins Strompuls: die Netzlast jeder Viertelstunde, 2008–2025",
             x=0.06, ha="left", fontsize=14, color="#191919", y=0.995)
fig.text(0.06, 0.965, "Je Zeile ein Jahr · waagerecht: Tag im Jahr · senkrecht: Uhrzeit "
         "(unten 0 Uhr, oben 24 Uhr) · dunkler = mehr Last",
         fontsize=9, color="#666666")
sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(vmin, vmax))
cax = fig.add_axes([0.70, 0.972, 0.27, 0.008])
cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
cb.set_label("Last in MW", fontsize=8, color="#666666", labelpad=2)
cb.ax.xaxis.set_label_position("top")
cb.ax.tick_params(labelsize=8, colors="#666666", length=0)
cb.outline.set_visible(False)
fig.text(0.06, 0.012, "Daten: Stromnetz Berlin GmbH, Veröffentlichungen nach EnWG/StromNZV "
         "(auch auf daten.berlin.de, CC BY). Ab 2021 rekonstruiert aus Hochspannungslast "
         "+ Einspeisung MS/NS.", fontsize=7, color="#666666")
plt.subplots_adjust(left=0.06, right=0.98, top=0.955, bottom=0.075, hspace=0.12)
fig.savefig(OUT, dpi=150, facecolor="white")
print("saved", OUT)
