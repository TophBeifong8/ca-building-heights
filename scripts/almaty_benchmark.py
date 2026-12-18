"""Almaty pilot areas: GlobalBuildingAtlas and 3D-GloBFP against the Pleiades 2017 nDSM.

The point cloud has no outlines, so each product is checked inside its own
outlines: reference height = median nDSM inside the footprint shrunk by 2 m
(the 90th percentile is kept too). This is a height check only.

Footprints with a reference under 2 m are flagged "low" and kept in the data.
almaty_low_flag.py looks at what they are.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box

from cabh.config import load_config
from cabh.footprints import footprint_heights
from cabh.metrics import block_bootstrap_ci, block_id, discrepancy_stats

CITY = "almaty"
HEIGHT_CLASSES = [0, 6, 15, 30, np.inf]
CLASS_NAMES = ["<6 m", "6-15 m", "15-30 m", ">30 m"]

cfg = load_config()
d = cfg["data_dir"]
th = cfg["thresholds"]
utm = cfg["cities"][CITY]["utm_epsg"]
pilots = cfg["pleiades_almaty"]["pilots"]
res = d.parent / "results"
out = d / "processed" / CITY
out.mkdir(parents=True, exist_ok=True)

products = {
    "gba": gpd.read_parquet(d / "interim" / "gba" / f"{CITY}.parquet").to_crs(utm),
    "globfp": gpd.read_parquet(d / "interim" / "globfp" / f"{CITY}.parquet").to_crs(utm),
}

rows = []
for name, prod in products.items():
    prod = prod[prod["area_m2"] >= th["min_building_area_m2"]]
    for pilot, p in pilots.items():
        area = box(*p["bounds"])
        sel = prod[prod.geometry.within(area)].copy()     # whole footprint inside the pilot
        h = footprint_heights(sel, d / "interim" / "pleiades_almaty" / f"{pilot}_ndsm.tif",
                              inner_buffer_m=th["footprint_inner_buffer_m"], min_valid=th["min_valid_pixels"])
        sel = sel.join(h)
        sel["product"], sel["pilot"] = name, pilot
        rows.append(sel)
        print(f"{name:7s} {pilot:10s} {len(sel):6,d} buildings, with reference height: {sel['ndsm_median'].notna().sum():,}")

b = gpd.GeoDataFrame(pd.concat(rows), crs=utm)
b["ref_height"] = b["ndsm_median"]
b["diff"] = b["height"] - b["ref_height"]
b["low"] = b["ref_height"] < 2
pts = b.representative_point()
b["block"] = block_id(pts.x.values, pts.y.values, th["spatial_block_m"])
b["height_class"] = pd.cut(b["ref_height"], HEIGHT_CLASSES, labels=CLASS_NAMES, right=False)
keep = ["product", "pilot", "height", "ref_height", "ndsm_p90", "valid_share", "diff", "low", "block",
        "height_class", "area_m2", "geometry"] + (["source"] if "source" in b else [])
b[keep].to_crs(4326).to_parquet(out / "pilot_buildings.parquet")

stats = []
ok = b[b["ref_height"].notna()]
for name, g0 in ok.groupby("product"):
    groups = [("all", "all", g0), ("all", "all (no low flag)", g0[~g0["low"]])]
    groups += [(pl, "all", g) for pl, g in g0.groupby("pilot")]
    groups += [("all", c, g) for c, g in g0.groupby("height_class", observed=True)]
    if name == "gba":
        groups += [("all", f"outline: {s}", g) for s, g in g0.groupby("source")]
    for pilot, cls, g in groups:
        s = discrepancy_stats(g["height"], g["ref_height"])
        s["low_share"] = g["low"].mean()
        s["me_p90_ref"] = (g["height"] - g["ndsm_p90"]).mean()
        if s["n"] >= 30 and g["block"].nunique() >= 3:
            s["me_ci_low"], s["me_ci_high"] = block_bootstrap_ci(g["diff"], g["block"])
        s["product"], s["pilot"], s["group"] = name, pilot, cls
        stats.append(s)

stats = pd.DataFrame(stats)
front = ["product", "pilot", "group"]
stats = stats[front + [c for c in stats.columns if c not in front]]
stats.to_csv(res / "almaty_pilot_discrepancy.csv", index=False, float_format="%.2f")
pd.set_option("display.width", 220)
print(stats.drop(columns=["intercept"]).round(2).to_string(index=False))
