"""Almaty: how often does one 3D-GloBFP outline cover several GlobalBuildingAtlas buildings?

A GBA building is counted inside a 3D-GloBFP outline if its inner point falls in it.
Needs almaty_benchmark.py. Writes results/almaty_outline_merge.csv
"""
import geopandas as gpd
import pandas as pd

from cabh.config import load_config

cfg = load_config()
d = cfg["data_dir"]
b = gpd.read_parquet(d / "processed" / "almaty" / "pilot_buildings.parquet").to_crs(32643)
gba = b[b["product"] == "gba"]
glo = b[(b["product"] == "globfp") & b["ref_height"].notna() & ~b["low"]].copy()

pts = gpd.GeoDataFrame(geometry=gba.representative_point().values, crs=32643)
j = gpd.sjoin(pts, glo[["geometry"]], predicate="within")
glo["n_gba"] = j.groupby("index_right").size().reindex(glo.index, fill_value=0)
glo["group"] = pd.cut(glo["n_gba"], [-1, 0, 1, 3, 1e9], labels=["0", "1", "2-3", "4+"])

rows = []
for grp, g in glo.groupby("group", observed=True):
    rows.append({"gba_buildings_inside": grp, "n": len(g), "share": len(g) / len(glo),
                 "mean_diff": g["diff"].mean(), "median_area_m2": g["area_m2"].median()})
out = pd.DataFrame(rows)
out.to_csv(d.parent / "results" / "almaty_outline_merge.csv", index=False, float_format="%.3f")
print(out.round(2).to_string(index=False))
