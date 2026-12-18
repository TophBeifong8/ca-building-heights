"""Almaty: which footprints get almost no height in the point cloud, and is it an outline shift?

1. Share of GlobalBuildingAtlas footprints with nDSM median < 2 m, by pilot area
   and footprint size.
2. Move all outlines by -4..+4 m in x and y (2 m steps) and see whether the
   median nDSM height or the low share gets clearly better.

Needs almaty_benchmark.py. Writes results/almaty_low_flag.csv and
results/almaty_outline_shift.csv
"""
import geopandas as gpd
import numpy as np
import pandas as pd

from cabh.config import load_config
from cabh.footprints import footprint_heights

cfg = load_config()
d = cfg["data_dir"]
th = cfg["thresholds"]
res = d.parent / "results"
pc_dir = d / "interim" / "pleiades_almaty"

b = gpd.read_parquet(d / "processed" / "almaty" / "pilot_buildings.parquet").to_crs(32643)
b = b[(b["product"] == "gba") & b["ref_height"].notna()]
b["size"] = pd.cut(b["area_m2"], [0, 100, 200, 500, np.inf], labels=["<100 m2", "100-200 m2", "200-500 m2", ">500 m2"])

rows = [{"pilot": "all", "size": "all", "n": len(b), "low_share": b["low"].mean()}]
for (pilot, size), g in b.groupby(["pilot", "size"], observed=True):
    rows.append({"pilot": pilot, "size": size, "n": len(g), "low_share": g["low"].mean()})
for size, g in b.groupby("size", observed=True):
    rows.append({"pilot": "all", "size": size, "n": len(g), "low_share": g["low"].mean()})
low = pd.DataFrame(rows)
low.to_csv(res / "almaty_low_flag.csv", index=False, float_format="%.3f")
print(low.round(3).to_string(index=False))

shift = []
for dx in range(-4, 5, 2):
    for dy in range(-4, 5, 2):
        hs = []
        for pilot, g in b.groupby("pilot"):
            moved = g.copy()
            moved["geometry"] = g.translate(dx, dy)
            hs.append(footprint_heights(moved, pc_dir / f"{pilot}_ndsm.tif", th["footprint_inner_buffer_m"],
                                        th["min_valid_pixels"])["ndsm_median"])
        h = pd.concat(hs).dropna()
        shift.append({"dx": dx, "dy": dy, "n": len(h), "median_height": h.median(), "low_share": (h < 2).mean()})
shift = pd.DataFrame(shift)
shift.to_csv(res / "almaty_outline_shift.csv", index=False, float_format="%.3f")
print(shift.sort_values("low_share").head(5).round(3).to_string(index=False))
print(shift[(shift.dx == 0) & (shift.dy == 0)].round(3).to_string(index=False))
