"""Bishkek: compare GlobalBuildingAtlas and 3D-GloBFP with the WorldView-2 2019 reference.

Steps:
1. Work only inside the area the reference covers (hull of all WV2 detections,
   cut to the city outline).
2. The reference outlines sit about 3 m off the product outlines (same direction
   for both products, so most likely image registration or roof lean in the
   WorldView-2 scene). We find that shift from loose matches (IoU >= 0.3) and
   move the reference by it before the real matching.
3. Match buildings one-to-one by footprint overlap (IoU >= 0.5).
4. Discrepancy = product height - reference height, overall and by height class.
5. Matching rates both ways, and a check with a softer IoU (0.3).

Writes data/processed/bishkek/matches_<product>.parquet and results/bishkek_*.csv
"""
import geopandas as gpd
import numpy as np
import pandas as pd

from cabh.cities import city_outline
from cabh.config import load_config
from cabh.matching import match_buildings
from cabh.metrics import block_bootstrap_ci, block_id, discrepancy_stats

CITY = "bishkek"
HEIGHT_CLASSES = [0, 6, 15, 30, np.inf]
CLASS_NAMES = ["<6 m", "6-15 m", "15-30 m", ">30 m"]

cfg = load_config()
d = cfg["data_dir"]
utm = cfg["cities"][CITY]["utm_epsg"]
th = cfg["thresholds"]
out = d / "processed" / CITY
out.mkdir(parents=True, exist_ok=True)
res = cfg["data_dir"].parent / "results"
res.mkdir(exist_ok=True)

# area covered by the reference image
wv2_all = gpd.read_file(next((d / "raw" / "watson2022").rglob("wv2_buildings_all.shp"))).to_crs(utm)
cover = wv2_all.union_all().convex_hull.intersection(city_outline(CITY, cfg).to_crs(utm).union_all())
print(f"reference area: {cover.area / 1e6:.1f} km2")


def inside(g):
    g = g[g["area_m2"] >= th["min_building_area_m2"]]
    pts = g.to_crs(utm).representative_point()
    return g[pts.within(cover)]


ref = inside(gpd.read_parquet(d / "interim" / "reference" / "bishkek_wv2_2019.parquet"))
products = {
    "gba": inside(gpd.read_parquet(d / "interim" / "gba" / f"{CITY}.parquet")),
    "globfp": inside(gpd.read_parquet(d / "interim" / "globfp" / f"{CITY}.parquet")),
}
print(f"reference buildings: {len(ref)}")



def median_shift(ref, prod):
    """Median x/y offset (metres) of product outlines against the reference."""
    m = match_buildings(ref, prod, utm, min_iou=0.3)
    a = ref.loc[m["ref_idx"]].to_crs(utm).centroid
    b = prod.loc[m["prod_idx"]].to_crs(utm).centroid
    return float(np.median(b.x.values - a.x.values)), float(np.median(b.y.values - a.y.values))


def moved(g, dx, dy):
    g = g.to_crs(utm).copy()
    g["geometry"] = g.translate(dx, dy)
    return g.to_crs(4326)


rates, stats = [], []
for name, prod in products.items():
    dx, dy = median_shift(ref, prod)
    m0 = match_buildings(ref, prod, utm, min_iou=th["match_iou"])
    ref_s = moved(ref, dx, dy)
    m = match_buildings(ref_s, prod, utm, min_iou=th["match_iou"])
    soft = match_buildings(ref_s, prod, utm, min_iou=0.3)
    soft.to_parquet(out / f"matches_soft_{name}.parquet")   # for bishkek_sensitivity.py
    rates.append({
        "product": name,
        "shift_dx_m": dx,
        "shift_dy_m": dy,
        "matched_before_shift": len(m0),
        "product_buildings": len(prod),
        "reference_buildings": len(ref),
        "matched_iou_0.5": len(m),
        "ref_found_share": len(m) / len(ref),
        "prod_matched_share": len(m) / len(prod),
        "matched_iou_0.3": len(soft),
        "median_iou": m["iou"].median(),
    })

    # where each matched building is, for spatial blocks
    pts = ref.loc[m["ref_idx"]].to_crs(utm).representative_point()
    m["block"] = block_id(pts.x.values, pts.y.values, th["spatial_block_m"])
    m["diff"] = m["prod_height"] - m["ref_height"]
    m["height_class"] = pd.cut(m["ref_height"], HEIGHT_CLASSES, labels=CLASS_NAMES, right=False)
    m["product"] = name
    m.to_parquet(out / f"matches_{name}.parquet")

    groups = [("all", m)] + [(c, g) for c, g in m.groupby("height_class", observed=True)]
    for cls, g in groups:
        s = discrepancy_stats(g["prod_height"], g["ref_height"])
        if s["n"] >= 30:
            lo, hi = block_bootstrap_ci(g["diff"], g["block"])
            s["me_ci_low"], s["me_ci_high"] = lo, hi
        s["product"], s["height_class"] = name, cls
        stats.append(s)

rates = pd.DataFrame(rates)
stats = pd.DataFrame(stats)
cols = ["product", "height_class"] + [c for c in stats.columns if c not in ("product", "height_class")]
stats = stats[cols]
rates.to_csv(res / "bishkek_matching.csv", index=False, float_format="%.3f")
stats.to_csv(res / "bishkek_discrepancy.csv", index=False, float_format="%.2f")
pd.set_option("display.width", 200)
print(rates.round(3).to_string(index=False))
print(stats.round(2).to_string(index=False))
