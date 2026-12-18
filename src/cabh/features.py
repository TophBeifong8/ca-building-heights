"""Building and neighbourhood features for the GeoAI part. No heights, no city name."""
import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import Resampling, reproject
from scipy.ndimage import uniform_filter
import shapely


def shape_features(g):
    """Footprint size and shape. g in metres (UTM)."""
    area = g.area
    perim = g.length
    rect = g.minimum_rotated_rectangle()
    coords = [np.asarray(r.exterior.coords) for r in rect]
    sides = np.array([[np.hypot(*(c[1] - c[0])), np.hypot(*(c[2] - c[1]))] for c in coords])
    return pd.DataFrame({
        "log_area": np.log10(area),
        "compactness": 4 * np.pi * area / perim ** 2,           # 1 = circle, small = long/complex
        "elongation": sides.max(axis=1) / np.maximum(sides.min(axis=1), 0.1),
        "n_vertices": shapely.get_num_coordinates(g.values) - 1,
    }, index=g.index)


def neighbourhood_features(g, all_buildings, radius=100.0):
    """Density around each building, from all buildings of the same product.

    builtup_share_100m: footprint area inside a 100 m circle around the
    building's centre, divided by the circle area. g and all_buildings in metres.
    """
    pts = all_buildings.geometry.centroid
    tree = shapely.STRtree(pts.values)
    c = g.geometry.centroid.values
    circles = shapely.buffer(c, radius)
    count, nn = [], []
    for p, circ in zip(c, circles):
        idx = tree.query(circ, predicate="contains")
        dist = shapely.distance(p, pts.values[idx])
        others = dist > 0.5                                  # not the building itself
        count.append(int(others.sum()))
        nn.append(dist[others].min() if others.any() else radius)

    polys = shapely.STRtree(all_buildings.geometry.values)
    ci, bi = polys.query(circles, predicate="intersects")
    inter = shapely.area(shapely.intersection(circles[ci], all_buildings.geometry.values[bi]))
    share = pd.Series(inter).groupby(ci).sum().reindex(range(len(c)), fill_value=0) / (np.pi * radius ** 2)
    return pd.DataFrame({"n_neighbours_100m": count, "builtup_share_100m": share.values, "nn_dist": nn},
                        index=g.index)


def terrain_slope(g, dem_paths, smooth_m=270.0):
    """Terrain slope (degrees) at each building, from Copernicus DEM 30 m.

    Copernicus DEM is a surface model, so buildings are in it. Smoothing over
    ~270 m keeps the slope of the land and washes out single buildings.
    """
    crs = g.crs
    xmin, ymin, xmax, ymax = g.total_bounds
    pad = 1000
    res = 30.0
    w = int((xmax - xmin + 2 * pad) / res)
    h = int((ymax - ymin + 2 * pad) / res)
    transform = rasterio.transform.from_origin(xmin - pad, ymax + pad, res, res)
    dem = np.full((h, w), np.nan, "float32")
    for p in dem_paths:
        with rasterio.open(p) as src:
            tmp = np.full((h, w), np.nan, "float32")
            reproject(rasterio.band(src, 1), tmp, dst_transform=transform, dst_crs=crs,
                      resampling=Resampling.bilinear, dst_nodata=np.nan)
            dem = np.where(np.isnan(dem), tmp, dem)
    k = int(round(smooth_m / res))
    dem_s = uniform_filter(np.nan_to_num(dem, nan=np.nanmean(dem)), size=k)
    gy, gx = np.gradient(dem_s, res)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    c = g.geometry.centroid
    rows, cols = rasterio.transform.rowcol(transform, c.x.values, c.y.values)
    return pd.Series(slope[np.asarray(rows), np.asarray(cols)], index=g.index, name="slope_deg")
