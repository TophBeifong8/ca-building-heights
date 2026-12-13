"""Check the Pleiades 2017 nDSM against 15 buildings measured in the field (Amey et al. 2021).

The field table gives where the person stood, plus distance and compass azimuth
to building corners. I place each corner, find the footprint it belongs to
(GlobalBuildingAtlas outlines), and take the nDSM height inside that footprint.
The compass azimuth is probably magnetic; I try 0 and 5 degrees east
declination and keep the one where corners fall closer to building edges.

Two more checks that do not depend on footprints:
- ground: DTM at the place the person stood vs their GNSS elevation
- roof: DSM near each corner vs GNSS elevation + measured vertical distance
The field "height" is measured from where the person stood, not from the foot
of the building. On a slope (Almaty rises to the south) these differ, so I also
make a second field height: roof elevation minus DTM at the corner.
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point

from cabh.config import load_config
from cabh.footprints import footprint_heights

cfg = load_config()
d = cfg["data_dir"]
ROOT = d.parent
UTM = 32643
pilots = cfg["pleiades_almaty"]["pilots"]

shots = pd.read_csv(ROOT / "reference" / "almaty_field_measurements_amey2021.csv")
field = pd.read_csv(ROOT / "reference" / "almaty_field_heights_amey2021.csv")
gba = gpd.read_parquet(d / "interim" / "gba" / "almaty.parquet").to_crs(UTM)
globfp = gpd.read_parquet(d / "interim" / "globfp" / "almaty.parquet").to_crs(UTM)


def corners(decl):
    az = np.radians(shots["azimuth_deg"] + decl)
    x = shots["obs_utm_x"] + shots["horizontal_dist_m"] * np.sin(az)
    y = shots["obs_utm_y"] + shots["horizontal_dist_m"] * np.cos(az)
    return gpd.GeoDataFrame(shots[["building"]], geometry=gpd.points_from_xy(x, y), crs=UTM)


def sample(path, xs, ys, radius_m=0.0):
    """Raster value at points; with radius, the highest value around the point."""
    import rasterio
    vals = []
    with rasterio.open(path) as src:
        k = int(round(radius_m / src.res[0]))
        for x, y in zip(xs, ys):
            r, c = src.index(x, y)
            a = src.read(1, window=((r - k, r + k + 1), (c - k, c + k + 1)), boundless=True,
                         fill_value=src.nodata).astype(float)
            a[a == src.nodata] = np.nan
            vals.append(np.nanmax(a) if np.isfinite(a).any() else np.nan)
    return np.array(vals)


best = None
for decl in (0.0, 5.0):
    c = corners(decl)
    near = gpd.sjoin_nearest(c, gba[["geometry"]], distance_col="dist")
    near = near[~near.index.duplicated()]
    score = near["dist"].median()
    print(f"declination {decl}: median corner-to-outline distance {score:.1f} m")
    if best is None or score < best[0]:
        best = (score, decl, near)
_, decl, near = best

# footprint of each building = the outline most of its corners are nearest to
pick = near.groupby("building")["index_right"].agg(lambda s: s.mode().iloc[0])
dist = near.groupby("building")["dist"].median()
fp = gba.loc[pick.values, ["geometry", "height"]].rename(columns={"height": "gba_height"})
fp.index = pick.index
fp["corner_dist_m"] = dist

# nDSM height, from whichever pilot raster covers the building
fp["ndsm_median"] = np.nan
fp["ndsm_p90"] = np.nan
for name, p in pilots.items():
    xmin, ymin, xmax, ymax = p["bounds"]
    sel = fp.geometry.centroid.x.between(xmin, xmax) & fp.geometry.centroid.y.between(ymin, ymax)
    f = d / "interim" / "pleiades_almaty" / f"{name}_ndsm.tif"
    if sel.any() and f.exists():
        h = footprint_heights(fp[sel], f, inner_buffer_m=cfg["thresholds"]["footprint_inner_buffer_m"],
                              min_valid=cfg["thresholds"]["min_valid_pixels"])
        fp.loc[sel, ["ndsm_median", "ndsm_p90"]] = h[["ndsm_median", "ndsm_p90"]].values

# 3D-GloBFP height for the same building: the outline overlapping most
ov = gpd.overlay(fp.reset_index()[["building", "geometry"]], globfp[["height", "geometry"]], how="intersection")
ov["a"] = ov.area
g = ov.sort_values("a").groupby("building").last()["height"]
fp["globfp_height"] = g

# ground and roof checks, per shot, then median per building
c = corners(decl)
shots["cx"], shots["cy"] = c.geometry.x, c.geometry.y
shots["roof_field"] = shots["obs_elev_m"] + shots["vertical_dist_m"]
for col in ["dtm_obs", "dsm_roof", "dtm_corner"]:
    shots[col] = np.nan
for name, p in pilots.items():
    xmin, ymin, xmax, ymax = p["bounds"]
    sel = shots["cx"].between(xmin, xmax) & shots["cy"].between(ymin, ymax)
    base = d / "interim" / "pleiades_almaty" / name
    if not sel.any() or not Path(f"{base}_dtm.tif").exists():
        continue
    s_ = shots[sel]
    shots.loc[sel, "dtm_obs"] = sample(f"{base}_dtm.tif", s_["obs_utm_x"], s_["obs_utm_y"])
    shots.loc[sel, "dsm_roof"] = sample(f"{base}_dsm.tif", s_["cx"], s_["cy"], radius_m=3)
    shots.loc[sel, "dtm_corner"] = sample(f"{base}_dtm.tif", s_["cx"], s_["cy"])
shots["ground_diff"] = shots["dtm_obs"] - shots["obs_elev_m"]
shots["roof_diff"] = shots["dsm_roof"] - shots["roof_field"]
shots["field_height_base"] = shots["roof_field"] - shots["dtm_corner"]
per_b = shots.groupby("building")[["ground_diff", "roof_diff", "field_height_base"]].median()

t = field.set_index("building").join(per_b).join(fp.drop(columns="geometry"))
for c in ["ndsm_median", "ndsm_p90", "gba_height", "globfp_height"]:
    t[f"{c}_diff"] = t[c] - t["field_height_m"]
    t[f"{c}_diff_base"] = t[c] - t["field_height_base"]
print(f"declination used: {decl}")
pd.set_option("display.width", 200)
print(t.round(1).to_string())
print("ground (DTM - GNSS), median per building:", t["ground_diff"].round(1).tolist())
print("roof (DSM - field roof), median per building:", t["roof_diff"].round(1).tolist())
for c in ["ndsm_median", "ndsm_p90", "gba_height", "globfp_height"]:
    for suf, label in [("_diff", "vs field height"), ("_diff_base", "vs roof - DTM")]:
        dd = t[f"{c}{suf}"].dropna()
        print(f"{c:14s} {label:15s} n={len(dd):2d}  mean {dd.mean():+.1f}  median {dd.median():+.1f}  MAE {dd.abs().mean():.1f} m")
out = ROOT / "results" / "almaty_field_check.csv"
t.round(2).to_csv(out)
fp.to_crs(4326).to_parquet(d / "interim" / "reference" / "almaty_field_buildings.parquet")
