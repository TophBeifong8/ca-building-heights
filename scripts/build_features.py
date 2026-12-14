"""One table of buildings with discrepancy and features, Almaty pilots + Bishkek.

Almaty: pilot buildings without the low flag (reference = Pleiades nDSM).
Bishkek: buildings matched to the WorldView-2 reference.
Features are computed on each product's own footprints.

Writes data/processed/geoai/buildings.parquet
"""
import geopandas as gpd
import pandas as pd

from cabh.config import load_config
from cabh.features import neighbourhood_features, shape_features, terrain_slope

cfg = load_config()
d = cfg["data_dir"]
out = d / "processed" / "geoai"
out.mkdir(parents=True, exist_ok=True)
dems = sorted((d / "raw" / "copdem").glob("*.tif"))

parts = []
for city in ["almaty", "bishkek"]:
    utm = cfg["cities"][city]["utm_epsg"]
    for prod in ["gba", "globfp"]:
        allb = gpd.read_parquet(d / "interim" / prod / f"{city}.parquet").to_crs(utm)
        if city == "almaty":
            b = gpd.read_parquet(d / "processed" / city / "pilot_buildings.parquet").to_crs(utm)
            b = b[(b["product"] == prod) & b["ref_height"].notna() & ~b["low"]]
            b = b[["diff", "ref_height", "height", "block", "geometry"] + (["source"] if prod == "gba" else [])]
        else:
            m = pd.read_parquet(d / "processed" / city / f"matches_{prod}.parquet")
            b = allb.loc[m["prod_idx"].values].copy()
            b["diff"] = m["diff"].values
            b["ref_height"] = m["ref_height"].values
            b["block"] = m["block"].values
            b = b[["diff", "ref_height", "height", "block", "geometry"] + (["source"] if prod == "gba" else [])]
        b = b.reset_index(drop=True)
        f = pd.concat([
            shape_features(b.geometry),
            neighbourhood_features(b, allb),
            terrain_slope(b, dems),
        ], axis=1)
        if prod == "gba":
            f["outline_osm"] = (b["source"] == "osm").astype(int)
        t = pd.concat([b.drop(columns=["source"], errors="ignore"), f], axis=1)
        t["city"], t["product"] = city, prod
        parts.append(gpd.GeoDataFrame(t, crs=utm).to_crs(4326))
        print(city, prod, len(t))

gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs=4326).to_parquet(out / "buildings.parquet")
