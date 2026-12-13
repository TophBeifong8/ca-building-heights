"""Match product buildings to reference buildings by footprint overlap."""
import numpy as np
import pandas as pd
import shapely


def match_buildings(ref, prod, utm_epsg, min_iou=0.5):
    """One-to-one matching by IoU (overlap area / union area).

    ref, prod: GeoDataFrames with a 'height' column.
    Pairs are taken from the best IoU down, and each building is used once.
    Returns a DataFrame: ref_idx, prod_idx, iou, ref_height, prod_height.
    """
    r = ref.to_crs(utm_epsg)
    p = prod.to_crs(utm_epsg)

    # candidate pairs: footprints that touch at all
    ri, pi = p.sindex.query(r.geometry, predicate="intersects")
    if len(ri) == 0:
        return pd.DataFrame(columns=["ref_idx", "prod_idx", "iou", "ref_height", "prod_height"])

    rg = r.geometry.values[ri]
    pg = p.geometry.values[pi]
    inter = shapely.area(shapely.intersection(rg, pg))
    union = shapely.area(rg) + shapely.area(pg) - inter
    iou = np.where(union > 0, inter / union, 0.0)

    pairs = pd.DataFrame({"r": ri, "p": pi, "iou": iou})
    pairs = pairs[pairs["iou"] >= min_iou].sort_values("iou", ascending=False)

    # greedy: best pair first, then drop everything that reuses a building
    used_r, used_p, keep = set(), set(), []
    for row in pairs.itertuples(index=False):
        if row.r in used_r or row.p in used_p:
            continue
        used_r.add(row.r)
        used_p.add(row.p)
        keep.append(row)
    m = pd.DataFrame(keep, columns=["r", "p", "iou"])

    return pd.DataFrame({
        "ref_idx": ref.index.values[m["r"].values],
        "prod_idx": prod.index.values[m["p"].values],
        "iou": m["iou"].values,
        "ref_height": ref["height"].values[m["r"].values],
        "prod_height": prod["height"].values[m["p"].values],
    })
