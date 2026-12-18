"""Almaty: CSF vs SMRF ground filter, side by side.

Needs both runs of almaty_pilot_ndsm.py (default and --ground smrf) and
almaty_field_check.py. Two checks:
1. Large buildings (GlobalBuildingAtlas outline >= 300 m2) that get an nDSM
   median under 2 m. Most of these are probably roofs taken as ground, but a
   wrong outline, a building that was not there in 2017 or a yard inside the
   outline can also do it. Does not use the field data.
2. nDSM median against the 15 field heights.
"""
import geopandas as gpd
import pandas as pd
from shapely.geometry import box

from cabh.config import load_config
from cabh.footprints import footprint_heights

cfg = load_config()
d = cfg["data_dir"]
th = cfg["thresholds"]
pc_dir = d / "interim" / "pleiades_almaty"
pilots = cfg["pleiades_almaty"]["pilots"]
gba = gpd.read_parquet(d / "interim" / "gba" / "almaty.parquet").to_crs(32643)
field = pd.read_csv(d.parent / "results" / "almaty_field_check.csv", index_col="building")
fb = gpd.read_parquet(d / "interim" / "reference" / "almaty_field_buildings.parquet").to_crs(32643)

rows = []
for tag, name in [("", "CSF"), ("smrf_", "SMRF")]:
    big = []
    for pilot, p in pilots.items():
        sel = gba[gba.geometry.within(box(*p["bounds"])) & (gba["area_m2"] >= 300)]
        h = footprint_heights(sel, pc_dir / f"{pilot}_{tag}ndsm.tif", th["footprint_inner_buffer_m"],
                              th["min_valid_pixels"])
        h["pilot"] = pilot
        big.append(h)
        v = h["ndsm_median"].dropna()
        rows.append({"filter": name, "check": f"large buildings with nDSM < 2 m, {pilot}",
                     "n": len(v), "value": (v < 2).mean()})
    big = pd.concat(big)
    v = big["ndsm_median"].dropna()
    rows.append({"filter": name, "check": "large buildings with nDSM < 2 m, all areas",
                 "n": len(v), "value": (v < 2).mean()})

    hf = pd.concat([footprint_heights(g, pc_dir / f"{pilot}_{tag}ndsm.tif", th["footprint_inner_buffer_m"],
                                      th["min_valid_pixels"]) for pilot, g in fb.groupby("pilot")])
    diff = hf["ndsm_median"] - field.loc[hf.index, "field_height_m"]
    rel = field.loc[hf.index, "geometry_clear"].astype(bool)
    for subset, dd in [("all 15", diff), ("geometry clear", diff[rel])]:
        rows.append({"filter": name, "check": f"field buildings, median difference, {subset}",
                     "n": int(dd.notna().sum()), "value": dd.median()})
        rows.append({"filter": name, "check": f"field buildings, MAE, {subset}",
                     "n": int(dd.notna().sum()), "value": dd.abs().mean()})

out = pd.DataFrame(rows)
out.to_csv(d.parent / "results" / "almaty_ground_filters.csv", index=False, float_format="%.3f")
print(out.round(3).to_string(index=False))
