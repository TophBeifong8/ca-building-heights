"""Almaty: is the low share of small footprints caused by the 2 m inner buffer?

The nDSM median is read with the footprint shrunk by 0, 1 and 2 m. If small
footprints only look low because the buffer leaves too little roof, the low
share should drop clearly with a smaller buffer.

Needs almaty_benchmark.py. Writes results/almaty_buffer_check.csv
"""
import geopandas as gpd
import numpy as np
import pandas as pd

from cabh.config import load_config
from cabh.footprints import footprint_heights

cfg = load_config()
d = cfg["data_dir"]
th = cfg["thresholds"]
pc_dir = d / "interim" / "pleiades_almaty"

b = gpd.read_parquet(d / "processed" / "almaty" / "pilot_buildings.parquet").to_crs(32643)
b = b[b["product"] == "gba"]
b["size"] = pd.cut(b["area_m2"], [0, 100, 200, 500, np.inf], labels=["<100 m2", "100-200 m2", "200-500 m2", ">500 m2"])

rows = []
for buf in [0.0, 1.0, 2.0]:
    h = pd.concat([footprint_heights(g, pc_dir / f"{pilot}_ndsm.tif", buf, th["min_valid_pixels"])
                   for pilot, g in b.groupby("pilot")])
    t = b[["size"]].join(h)
    for size, g in [("all", t)] + list(t.groupby("size", observed=True)):
        v = g["ndsm_median"].dropna()
        rows.append({"buffer_m": buf, "size": size, "n": len(v), "low_share": (v < 2).mean(),
                     "median_height": v.median(), "median_pixels": g["n_pixels"].median()})

out = pd.DataFrame(rows)
out.to_csv(d.parent / "results" / "almaty_buffer_check.csv", index=False, float_format="%.3f")
print(out.round(3).to_string(index=False))
