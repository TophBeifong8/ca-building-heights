"""Almaty field check: heights against the field, and a map of every building."""
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds

from cabh.config import load_config

cfg = load_config()
d = cfg["data_dir"]
root = d.parent
figs = root / "results" / "figures"
t = pd.read_csv(root / "results" / "almaty_field_check.csv", index_col="building")

# 1. scatter: estimates against the published field height
fig, ax = plt.subplots(figsize=(5.8, 5.4), constrained_layout=True)
ax.plot([0, 110], [0, 110], color="black", lw=0.8)
for col, label, color, m in [("ndsm_median", "Pléiades 2017 nDSM (median)", "#2b6a8f", "o"),
                             ("gba_height", "GlobalBuildingAtlas", "#b3541e", "s"),
                             ("globfp_height", "3D-GloBFP", "#6b8e3a", "^")]:
    for ok, face in [(True, color), (False, "none")]:
        g = t[t["reliable"] == ok]
        ax.scatter(g["field_height_m"], g[col], marker=m, s=38, facecolors=face, edgecolors=color,
                   label=label if ok else None)
for b, r in t.iterrows():
    ax.annotate(str(b), (r["field_height_m"], r["ndsm_median"]), xytext=(4, -3),
                textcoords="offset points", fontsize=7, color="#2b6a8f")
ax.set_xlim(0, 110)
ax.set_ylim(0, 110)
ax.set_aspect("equal")
ax.set_xlabel("field height (Amey et al. 2021), m")
ax.set_ylabel("estimated height, m")
ax.set_title("Almaty, 15 buildings measured in the field\nfilled: reliable match, open: ambiguous", fontsize=10)
ax.legend(frameon=False, loc="upper left", fontsize=8)
fig.savefig(figs / "almaty_field_check.png", dpi=200)

# 2. map: one panel per building, nDSM with outline, corners and observer
fb = gpd.read_parquet(d / "interim" / "reference" / "almaty_field_buildings.parquet").to_crs(32643)
cn = gpd.read_parquet(d / "interim" / "reference" / "almaty_field_corners.parquet").to_crs(32643)
shots = pd.read_csv(root / "reference" / "almaty_field_measurements_amey2021.csv")
obs = shots.groupby("building")[["obs_utm_x", "obs_utm_y"]].first()

fig, axes = plt.subplots(3, 5, figsize=(13, 8.2), constrained_layout=True)
for ax, (b, r) in zip(axes.ravel(), fb.iterrows()):
    pts = cn[cn["building"] == b]
    xs = list(pts.geometry.x) + [obs.loc[b, "obs_utm_x"]] + list(r.geometry.exterior.xy[0])
    ys = list(pts.geometry.y) + [obs.loc[b, "obs_utm_y"]] + list(r.geometry.exterior.xy[1])
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    half = max(max(xs) - min(xs), max(ys) - min(ys)) / 2 + 15
    box = (cx - half, cy - half, cx + half, cy + half)
    with rasterio.open(d / "interim" / "pleiades_almaty" / f"{r['pilot']}_ndsm.tif") as src:
        a = src.read(1, window=from_bounds(*box, transform=src.transform), boundless=True, fill_value=src.nodata)
        a = np.where(a == src.nodata, np.nan, a)
    ax.imshow(a, extent=(box[0], box[2], box[1], box[3]), cmap="Greys", vmin=0, vmax=max(30, np.nanpercentile(a, 99)))
    gpd.GeoSeries([r.geometry]).boundary.plot(ax=ax, color="#b3541e", lw=1.2)
    ax.scatter(pts.geometry.x, pts.geometry.y, s=14, color="#2b6a8f", zorder=3)
    ax.scatter(obs.loc[b, "obs_utm_x"], obs.loc[b, "obs_utm_y"], marker="*", s=60, color="#d4a017", zorder=3)
    tag = "reliable" if r["reliable"] else "ambiguous"
    ax.set_title(f"{b}: {t.loc[b, 'field_height_m']:.0f} m in field, nDSM {t.loc[b, 'ndsm_median']:.0f} m\n{tag}",
                 fontsize=8, color="black" if r["reliable"] else "#b3541e")
    ax.set_xlim(box[0], box[2])
    ax.set_ylim(box[1], box[3])
    ax.set_axis_off()
fig.suptitle("Field buildings: nDSM (darker = higher), chosen outline (orange), corners (blue), observer (star)",
             fontsize=10)
fig.savefig(figs / "almaty_field_buildings_map.png", dpi=150)
print("saved")
