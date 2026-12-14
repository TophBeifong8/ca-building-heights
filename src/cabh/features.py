"""Simple description of each building and its surroundings, for the GeoAI part.

None of these use the product's height, the reference height, or the city name.
"""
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
    """How dense the surroundings are, using all buildings of the same product.

    g and all_buildings in the same metric CRS.
    """
    pts = all_buildings.geometry.centroid
    areas = all_buildings.geometry.area.values
    tree = shapely.STRtree(pts.values)
    c = g.geometry.centroid
    count, share, nn = [], [], []
    circle = np.pi * radius ** 2
    for p in c.values:
        idx = tree.query(p.buffer(radius), predicate="contains")
        d = shapely.distance(p, pts.values[idx])
        others = d > 0.5                                     # drop the building itself
        count.append(int(others.sum()))
        share.append(areas[idx].sum() / circle)
        nn.append(d[others].min() if others.any() else radius)
    return pd.DataFrame({"n_neighbours_100m": count, "builtup_share_100m": share, "nn_dist": nn}, index=g.index)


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
