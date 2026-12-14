"""Export small building sets for the 3D web map (web/data/*.json).

Almaty: the centre pilot area. Bishkek: a 2 x 2 km box in the centre.
Each record: outline (lon/lat, 6 decimals), product height, reference height.
"""
import json

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box

from cabh.config import load_config

cfg = load_config()
d = cfg["data_dir"]
out = d.parent / "web" / "data"
out.mkdir(parents=True, exist_ok=True)


def ring(geom):
    g = max(geom.geoms, key=lambda x: x.area) if geom.geom_type == "MultiPolygon" else geom
    g = g.simplify(0.000005)                      # about 0.5 m, keeps the files small
    return [[round(x, 6), round(y, 6)] for x, y in g.exterior.coords]


def rec(geom, h, ref):
    return {"p": ring(geom), "h": None if pd.isna(h) else round(float(h), 1),
            "r": None if pd.isna(ref) else round(float(ref), 1)}


sets = {}
# Almaty centre pilot
b = gpd.read_parquet(d / "processed" / "almaty" / "pilot_buildings.parquet")
b = b[(b["pilot"] == "centre") & b["ref_height"].notna() & ~b["low"]]   # same buildings as in the analysis
for prod in ["gba", "globfp"]:
    s = b[b["product"] == prod]
    sets[f"almaty_{prod}"] = [rec(g, h, r) for g, h, r in zip(s.geometry, s["height"], s["ref_height"])]

# Bishkek, 2 x 2 km around the centre
utm = cfg["cities"]["bishkek"]["utm_epsg"]
c = gpd.GeoSeries.from_xy([74.595], [42.873], crs=4326).to_crs(utm).iloc[0]
area = gpd.GeoSeries([box(c.x - 1000, c.y - 1000, c.x + 1000, c.y + 1000)], crs=utm).to_crs(4326).iloc[0]
ref = gpd.read_parquet(d / "interim" / "reference" / "bishkek_wv2_2019.parquet")
ref = ref[ref.geometry.within(area)]
sets["bishkek_ref"] = [rec(g, h, h) for g, h in zip(ref.geometry, ref["height"])]
for prod in ["gba", "globfp"]:
    m = pd.read_parquet(d / "processed" / "bishkek" / f"matches_{prod}.parquet")
    p = gpd.read_parquet(d / "interim" / prod / "bishkek.parquet").loc[m["prod_idx"].values]
    p["ref"] = m["ref_height"].values
    p = p[p.geometry.within(area)]
    sets[f"bishkek_{prod}"] = [rec(g, h, r) for g, h, r in zip(p.geometry, p["height"], p["ref"])]

for k, v in sets.items():
    (out / f"{k}.json").write_text(json.dumps(v, separators=(",", ":")))
    print(k, len(v), f"{(out / f'{k}.json').stat().st_size / 1e3:.0f} KB")
