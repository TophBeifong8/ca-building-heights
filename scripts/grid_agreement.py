"""How much do the three products agree on the 100 m grid, city by city?

Heights are only compared in cells where the products see about the same
amount of building: GlobalBuildingAtlas and 3D-GloBFP both cover at least 10%
of the cell with buildings, and their built-up areas differ by at most 20%.
GHS-BUILT-H must have a height there too. All three are compared on exactly
the same cells.

In Bishkek the WorldView-2 reference is also put on the grid (inside the area
it covers) as a check of GHS-BUILT-H against independent data.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from cabh.config import load_config
from cabh.grid import buildings_to_cells

cfg = load_config()
d = cfg["data_dir"]
th = cfg["thresholds"]
res = d.parent / "results"
CELL_AREA = 100 * 100
PAIRS = [("gba", "globfp"), ("gba", "ghs"), ("globfp", "ghs")]


def comparable(c):
    a1, a2 = c["gba_area"], c["globfp_area"]
    share_ok = (a1 / CELL_AREA >= th["min_builtup_share"]) & (a2 / CELL_AREA >= th["min_builtup_share"])
    diff_ok = (a1 - a2).abs() / np.maximum(a1, a2) <= th["max_builtup_area_diff"]
    return share_ok & diff_ok & (c["ghs_height"] > 0) & c["gba_height"].notna() & c["globfp_height"].notna()


rows, med = [], []
for city in cfg["cities"]:
    c = gpd.read_parquet(d / "processed" / "grid" / f"{city}.parquet")
    c = c.rename(columns={"ghs_height": "ghs"}).rename(columns={"gba_height": "gba", "globfp_height": "globfp"})
    c["ghs_height"] = c["ghs"]
    c["gba_height"], c["globfp_height"] = c["gba"], c["globfp"]
    ok = comparable(c)
    s = c[ok]
    med.append({"city": city, "cells": len(c), "comparable": int(ok.sum()),
                "comparable_share": ok.mean(),
                "built_cells_gba": int((c["gba_area"] > 0).sum()),
                "median_gba": s["gba"].median(), "median_globfp": s["globfp"].median(),
                "median_ghs": s["ghs"].median()})
    for a, b in PAIRS:
        diff = s[a] - s[b]
        rows.append({"city": city, "pair": f"{a} - {b}", "n": len(s), "me": diff.mean(),
                     "median": diff.median(), "mae": diff.abs().mean(),
                     "spearman": spearmanr(s[a], s[b]).statistic})

# Bishkek: reference on the grid
city = "bishkek"
c = gpd.read_parquet(d / "processed" / "grid" / f"{city}.parquet")
ref = gpd.read_parquet(d / "interim" / "reference" / "bishkek_wv2_2019.parquet")
wv2 = gpd.read_file(next((d / "raw" / "watson2022").rglob("wv2_buildings_all.shp")))
hull = wv2.to_crs(c.crs).union_all().convex_hull
c = c[c.geometry.within(hull)]
c = c.join(buildings_to_cells(ref, c, "ref"))
ok = (c["ref_area"] / CELL_AREA >= th["min_builtup_share"]) & (c["ghs_height"] > 0)
s = c[ok]
for col in ["ghs_height", "gba_height", "globfp_height"]:
    t = s[s[col].notna()]
    diff = t[col] - t["ref_height"]
    rows.append({"city": "bishkek (vs WV2 reference)", "pair": f"{col.replace('_height', '')} - reference",
                 "n": len(t), "me": diff.mean(), "median": diff.median(), "mae": diff.abs().mean(),
                 "spearman": spearmanr(t[col], t["ref_height"]).statistic})

rows = pd.DataFrame(rows)
med = pd.DataFrame(med)
rows.to_csv(res / "grid_agreement.csv", index=False, float_format="%.2f")
med.to_csv(res / "grid_cells_by_city.csv", index=False, float_format="%.2f")
pd.set_option("display.width", 200)
print(med.round(2).to_string(index=False))
print(rows.round(2).to_string(index=False))
