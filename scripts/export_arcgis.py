"""Layers for ArcGIS Online in EPSG:4326 (data/export/arcgis/).

Each layer is saved twice: as a zipped shapefile and as GeoJSON (geojson/).
GeoJSON is one plain file, which is easier on a Mac (Safari unzips downloads).
The grid GeoJSON is split by city to keep the files small.

Shapefile field names are at most 10 characters, so names are short:
h_ref  reference height, m        h_gba  GlobalBuildingAtlas height, m
h_glob 3D-GloBFP height, m        h_ghs  GHS-BUILT-H height, m
d_gba  h_gba - h_ref              d_glob h_glob - h_ref
d_gba_glob  h_gba - h_glob (grid)
c_gba, c_glob  the same differences in 5 classes (Bishkek centre only)
c_diff  the same classes in the Almaty scene layers

Colours used for the classes in the ArcGIS scenes:
1 lower by 10+ m   #1e60b0      4 higher by 3-10 m  #ed55a6
2 lower by 3-10 m  #149ece      5 higher by 10+ m   #f71115
3 within 3 m       #ffffff      6 not matched / not checked  #a8a8a8
"""
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd

from cabh.config import load_config

cfg = load_config()
d = cfg["data_dir"]
th = cfg["thresholds"]
out = d / "export" / "arcgis"
out.mkdir(parents=True, exist_ok=True)


def save(g, name):
    g = g.to_crs(4326)
    folder = out / name
    folder.mkdir(exist_ok=True)
    g.to_file(folder / f"{name}.shp")
    with zipfile.ZipFile(out / f"{name}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in folder.iterdir():
            z.write(f, f.name)
    gj = out / "geojson"
    gj.mkdir(exist_ok=True)
    if name == "grid100m_six_cities":
        for city, part in g.groupby("city"):
            part.to_file(gj / f"grid100m_{city}.geojson", driver="GeoJSON", COORDINATE_PRECISION=6)
    else:
        g.to_file(gj / f"{name}.geojson", driver="GeoJSON", COORDINATE_PRECISION=6)
    print(f"{name}: {len(g):,} features, {(out / f'{name}.zip').stat().st_size / 1e6:.1f} MB")


# 1. city outlines
b = gpd.read_parquet(d / "interim" / "city_boundaries.parquet")
save(b[["city", "geometry"]], "city_outlines")

# 2. 100 m grid, comparable cells, all six cities
parts = []
for city in cfg["cities"]:
    c = gpd.read_parquet(d / "processed" / "grid" / f"{city}.parquet")
    a1, a2 = c["gba_area"], c["globfp_area"]
    ok = ((a1 / 1e4 >= th["min_builtup_share"]) & (a2 / 1e4 >= th["min_builtup_share"])
          & ((a1 - a2).abs() / np.maximum(a1, a2) <= th["max_builtup_area_diff"])
          & c["gba_height"].notna() & c["globfp_height"].notna() & (c["ghs_height"] > 0))
    s = c[ok]
    parts.append(gpd.GeoDataFrame({
        "city": city, "h_gba": s["gba_height"].round(1), "h_glob": s["globfp_height"].round(1),
        "h_ghs": s["ghs_height"].round(1), "d_gba_glob": (s["gba_height"] - s["globfp_height"]).round(1),
        "n_gba": s["gba_count"], "n_glob": s["globfp_count"]}, geometry=s.geometry, crs=c.crs))
save(gpd.GeoDataFrame(pd.concat(parts), crs=parts[0].crs), "grid100m_six_cities")

# 3. Almaty pilot buildings (GBA outlines), heights from all sources
p = gpd.read_parquet(d / "processed" / "almaty" / "pilot_buildings.parquet")
p = p[p["ref_height"].notna() & ~p["low"]]
g = p[p["product"] == "gba"].copy()
gf = p[p["product"] == "globfp"]
al = gpd.GeoDataFrame({"area": g["pilot"], "h_ref": g["ref_height"].round(1), "h_gba": g["height"].round(1),
                       "d_gba": (g["height"] - g["ref_height"]).round(1)}, geometry=g.geometry, crs=g.crs)
save(al, "almaty_buildings_gba")
alf = gpd.GeoDataFrame({"area": gf["pilot"], "h_ref": gf["ref_height"].round(1), "h_glob": gf["height"].round(1),
                        "d_glob": (gf["height"] - gf["ref_height"]).round(1)}, geometry=gf.geometry, crs=gf.crs)
save(alf, "almaty_buildings_3dglobfp")

# 4. Bishkek: reference buildings with matched product heights
ref = gpd.read_parquet(d / "interim" / "reference" / "bishkek_wv2_2019.parquet")
utm = cfg["cities"]["bishkek"]["utm_epsg"]
geom = ref.geometry.to_crs(utm).simplify(0.5).to_crs(4326)   # reference outlines are very detailed; 0.5 m is enough for a map
bk = gpd.GeoDataFrame({"h_ref": ref["height"].round(1)}, geometry=geom, crs=4326)
for prod, col in [("gba", "h_gba"), ("globfp", "h_glob")]:
    m = pd.read_parquet(d / "processed" / "bishkek" / f"matches_{prod}.parquet").set_index("ref_idx")
    bk[col] = m["prod_height"].round(1).reindex(bk.index)
bk["d_gba"] = (bk["h_gba"] - bk["h_ref"]).round(1)
bk["d_glob"] = (bk["h_glob"] - bk["h_ref"]).round(1)
save(bk, "bishkek_buildings_reference")

# Classes for maps that can only colour by category (ArcGIS Scene Viewer):
# product minus reference, 5 classes, plus "not matched"
def diff_class(d):
    bins = [-np.inf, -10, -3, 3, 10, np.inf]
    labels = ["1 lower by 10+ m", "2 lower by 3-10 m", "3 within 3 m", "4 higher by 3-10 m", "5 higher by 10+ m"]
    c = pd.cut(d, bins, labels=labels).astype(object)
    return c.where(d.notna(), "6 not matched")


bk["c_gba"] = diff_class(bk["d_gba"])
bk["c_glob"] = diff_class(bk["d_glob"])

# smaller piece for a 3D scene: 2 x 2 km in central Bishkek (same box as the web map)
from shapely.geometry import box
utm = cfg["cities"]["bishkek"]["utm_epsg"]
c = gpd.GeoSeries.from_xy([74.595], [42.873], crs=4326).to_crs(utm).iloc[0]
centre = gpd.GeoSeries([box(c.x - 1000, c.y - 1000, c.x + 1000, c.y + 1000)], crs=utm).to_crs(4326).iloc[0]
save(bk[bk.to_crs(4326).geometry.within(centre)], "bishkek_buildings_centre")

# 5. Almaty field buildings (Amey et al. 2021)
fb = gpd.read_parquet(d / "interim" / "reference" / "almaty_field_buildings.parquet").reset_index()
t = pd.read_csv(d.parent / "results" / "almaty_field_check.csv").set_index("building")
fb["h_field"] = fb["building"].map(t["field_height_base"]).round(1)
fb["h_ref"] = fb["building"].map(t["ndsm_p90"]).round(1)
save(fb[["building", "h_field", "h_ref", "gba_height", "globfp_height", "geometry"]]
     .rename(columns={"gba_height": "h_gba", "globfp_height": "h_glob"}), "almaty_field_buildings")

# 6. Almaty 3D scene: centre and southwest pilot areas, one layer per product.
# Each product has its own outlines, so the reference height is taken inside each outline.
# Footprints where the point cloud shows almost no height (small houses) are kept as "6 not checked".
p = gpd.read_parquet(d / "processed" / "almaty" / "pilot_buildings.parquet")
p = p[p["pilot"].isin(["centre", "southwest"]) & p["ref_height"].notna()]
for prod, name in [("gba", "almaty_scene_gba"), ("globfp", "almaty_scene_3dglobfp")]:
    s = p[p["product"] == prod]
    diff = (s["height"] - s["ref_height"]).where(~s["low"])
    c = diff_class(diff).where(~s["low"], "6 not checked")
    save(gpd.GeoDataFrame({"area": s["pilot"], "h_ref": s["ref_height"].round(1), "h_prod": s["height"].round(1),
                           "diff": diff.round(1), "c_diff": c}, geometry=s.geometry, crs=s.crs), name)
