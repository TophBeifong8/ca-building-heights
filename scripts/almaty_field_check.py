"""Pleiades 2017 nDSM against 15 buildings measured in the field (Amey et al. 2021).

Corners are placed from the observer position, distance and compass azimuth.
Each building gets the GlobalBuildingAtlas outline most of its corners fall on,
and the nDSM median is read inside it as in almaty_benchmark.py.

Field heights are taken as given in Figure S7 (reference/almaty_field_heights_amey2021.csv).
They equal the vertical distance in Table S5 plus about 1.8 m, the device height,
which the authors don't give. The 1.8 m estimate is used only in the two extra
checks that start from single shots: the ground-adjusted height and the roof check.
Ground-adjusted field height = DTM at the observer + 1.8 m + vertical distance
- DTM at the corner. Both ground values come from the point cloud, so the GNSS
heights (a different height system) are not mixed in. Not independent either.

Two flags:
- geometry_clear: at least 75% of the corners are assigned to the same nearest
  outline, their median distance to it is <= 3 m, and no other field building
  uses that outline. Geometry only, this is the main subset.
- roof_consistent: the point cloud roof next to the corners (DSM minus DTM at the
  observer) is within 5 m of the measured roof height above the observer. This
  uses the point cloud itself, so it is only a sensitivity check. Added after
  building 15 turned out to sit next to a tower.

Compass: the azimuths are probably magnetic. The magnetic declination in Almaty
is about 5 degrees east, so the main run turns them by 5 degrees. The earlier
version picked 0 or 5 degrees by which put the corners closer to the GBA outlines;
now both are run and written to almaty_field_check_declination.csv.
"""

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

from cabh.config import load_config
from cabh.footprints import footprint_heights

INSTRUMENT_M = 1.8
DECLINATION = 5.0       # main run; 0.0 as a check

cfg = load_config()
d = cfg["data_dir"]
ROOT = d.parent
UTM = 32643
pilots = cfg["pleiades_almaty"]["pilots"]
pc_dir = d / "interim" / "pleiades_almaty"

SHOTS = pd.read_csv(ROOT / "reference" / "almaty_field_measurements_amey2021.csv")
field = pd.read_csv(ROOT / "reference" / "almaty_field_heights_amey2021.csv").set_index("building")
gba = gpd.read_parquet(d / "interim" / "gba" / "almaty.parquet").to_crs(UTM)
globfp = gpd.read_parquet(d / "interim" / "globfp" / "almaty.parquet").to_crs(UTM)


def corners(decl):
    shots = SHOTS
    az = np.radians(shots["azimuth_deg"] + decl)
    x = shots["obs_utm_x"] + shots["horizontal_dist_m"] * np.sin(az)
    y = shots["obs_utm_y"] + shots["horizontal_dist_m"] * np.cos(az)
    return gpd.GeoDataFrame(shots[["building"]], geometry=gpd.points_from_xy(x, y), crs=UTM)


def sample(path, xs, ys, radius_m=0.0):
    """Raster value at points; with a radius, the highest value around each point."""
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


def pilot_of(x, y):
    for name, p in pilots.items():
        xmin, ymin, xmax, ymax = p["bounds"]
        if xmin <= x <= xmax and ymin <= y <= ymax:
            return name
    return None


def field_check(decl):
    shots = SHOTS.copy()
    near = gpd.sjoin_nearest(corners(decl), gba[["geometry"]], distance_col="dist")
    near = near[~near.index.duplicated()]

    pick = near.groupby("building")["index_right"].agg(lambda s: s.mode().iloc[0])
    fp = gba.loc[pick.values, ["geometry", "height"]].rename(columns={"height": "gba_height"})
    fp.index = pick.index
    fp["outline_id"] = pick.values
    fp["corner_dist_m"] = near.groupby("building")["dist"].median()
    fp["corners_on_outline"] = near.assign(on=near["index_right"] == near["building"].map(pick)) \
        .groupby("building")["on"].mean()
    fp["pilot"] = [pilot_of(p.x, p.y) for p in fp.geometry.centroid]

    for col in ["ndsm_median", "ndsm_p90"]:
        fp[col] = np.nan
    for name, g in fp.groupby("pilot"):
        h = footprint_heights(g, pc_dir / f"{name}_ndsm.tif", inner_buffer_m=cfg["thresholds"]["footprint_inner_buffer_m"],
                              min_valid=cfg["thresholds"]["min_valid_pixels"])
        fp.loc[g.index, ["ndsm_median", "ndsm_p90"]] = h[["ndsm_median", "ndsm_p90"]].values

    # 3D-GloBFP: the outline overlapping the GBA outline most
    ov = gpd.overlay(fp.reset_index()[["building", "geometry"]], globfp[["height", "geometry"]], how="intersection")
    ov["a"] = ov.area
    fp["globfp_height"] = ov.sort_values("a").groupby("building").last()["height"]

    # per shot: ground at observer, roof near corner, ground at corner
    c = corners(decl)
    shots["cx"], shots["cy"] = c.geometry.x, c.geometry.y
    shots["roof_field"] = shots["obs_elev_m"] + INSTRUMENT_M + shots["vertical_dist_m"]   # GNSS heights
    shots["pilot"] = [pilot_of(x, y) for x, y in zip(shots["cx"], shots["cy"])]
    for col in ["dtm_obs", "dsm_roof", "dtm_corner"]:
        shots[col] = np.nan
    for name, s_ in shots.groupby("pilot"):
        base = pc_dir / name
        shots.loc[s_.index, "dtm_obs"] = sample(f"{base}_dtm.tif", s_["obs_utm_x"], s_["obs_utm_y"])
        shots.loc[s_.index, "dsm_roof"] = sample(f"{base}_dsm.tif", s_["cx"], s_["cy"], radius_m=3)
        shots.loc[s_.index, "dtm_corner"] = sample(f"{base}_dtm.tif", s_["cx"], s_["cy"])
    shots["ground_diff"] = shots["dtm_obs"] - shots["obs_elev_m"]
    # roof check in the point cloud's own heights: roof above the observer's ground
    shots["roof_diff"] = (shots["dsm_roof"] - shots["dtm_obs"]) - (shots["vertical_dist_m"] + INSTRUMENT_M)
    shots["field_height_adj"] = shots["dtm_obs"] + INSTRUMENT_M + shots["vertical_dist_m"] - shots["dtm_corner"]
    per_b = shots.groupby("building")[["ground_diff", "roof_diff", "field_height_adj"]].median()

    t = field.join(per_b).join(fp.drop(columns="geometry"))
    shared = t["outline_id"].duplicated(keep=False)
    t["geometry_clear"] = (t["corner_dist_m"] <= 3) & (t["corners_on_outline"] >= 0.75) & ~shared
    t["roof_consistent"] = t["roof_diff"].abs() <= 5
    for col in ["ndsm_median", "ndsm_p90", "gba_height", "globfp_height"]:
        t[f"{col}_diff"] = t[col] - t["field_height_m"]
        t[f"{col}_diff_adj"] = t[col] - t["field_height_adj"]

    rows = []
    subsets = [("all 15", t), ("geometry clear", t[t["geometry_clear"]]),
               ("geometry clear and roof consistent (check)", t[t["geometry_clear"] & t["roof_consistent"]])]
    for subset, g in subsets:
        for col in ["ndsm_median", "ndsm_p90", "gba_height", "globfp_height"]:
            for suf, ref in [("_diff", "field height"), ("_diff_adj", "ground-adjusted field height")]:
                dd = g[f"{col}{suf}"].dropna()
                rows.append({"subset": subset, "estimate": col, "against": ref, "n": len(dd),
                             "median": dd.median(), "mean": dd.mean(), "mae": dd.abs().mean()})
    return t, pd.DataFrame(rows), fp, corners(decl)


t, summary, fp, c = field_check(DECLINATION)

# the same with 0 degrees, for the declination check
check = []
for decl in (DECLINATION, 0.0):
    t_d, s_d, _, _ = field_check(decl)
    s_d = s_d[(s_d["estimate"] == "ndsm_median") & (s_d["against"] == "field height")]
    for _, r in s_d.iterrows():
        sub = {"all 15": t_d, "geometry clear": t_d[t_d["geometry_clear"]]}.get(r["subset"])
        if sub is None:
            sub = t_d[t_d["geometry_clear"] & t_d["roof_consistent"]]
        check.append({"declination_deg": decl, "subset": r["subset"], "n": r["n"],
                      "median": r["median"], "mae": r["mae"],
                      "median_corner_dist_m": t_d["corner_dist_m"].median(),
                      "buildings": " ".join(str(b) for b in sub.index)})
check = pd.DataFrame(check)

pd.set_option("display.width", 200)
print(t[["field_height_m", "field_height_adj", "ndsm_median", "corner_dist_m", "corners_on_outline",
         "roof_diff", "geometry_clear", "roof_consistent"]].round(1).to_string())
print(summary.round(1).to_string(index=False))

t.drop(columns="outline_id").round(2).to_csv(ROOT / "results" / "almaty_field_check.csv")
summary.round(2).to_csv(ROOT / "results" / "almaty_field_check_summary.csv", index=False)
check.round(2).to_csv(ROOT / "results" / "almaty_field_check_declination.csv", index=False)
print(check.round(2).to_string(index=False))
out = d / "interim" / "reference"
out.mkdir(parents=True, exist_ok=True)
fp.join(t[["geometry_clear", "roof_consistent"]]).to_crs(4326).to_parquet(out / "almaty_field_buildings.parquet")
c.join(SHOTS[["corner"]]).to_crs(4326).to_parquet(out / "almaty_field_corners.parquet")
