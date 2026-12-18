"""Put buildings on the GHSL 100 m grid (Mollweide, equal area)."""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.merge import merge
from shapely.geometry import box

GRID_CRS = "ESRI:54009"
CELL = 100.0


def city_cells(outline, tif_paths, value_name):
    """All 100 m cells whose centre is inside the city, with the raster value.

    tif_paths: GHSL tiles (any that may cover the city); they are merged.
    Returns a GeoDataFrame with cell_id, the value, and the cell square.
    """
    o = outline.to_crs(GRID_CRS).union_all()
    xmin, ymin, xmax, ymax = o.bounds
    xmin, ymin = np.floor(xmin / CELL) * CELL, np.floor(ymin / CELL) * CELL
    xmax, ymax = np.ceil(xmax / CELL) * CELL, np.ceil(ymax / CELL) * CELL
    srcs = [rasterio.open(p) for p in tif_paths]
    srcs = [s for s in srcs if not rasterio.coords.disjoint_bounds(s.bounds, (xmin, ymin, xmax, ymax))]
    arr, tr = merge(srcs, bounds=(xmin, ymin, xmax, ymax), res=CELL, nodata=-1)
    nodata = srcs[0].nodata
    for s in srcs:
        s.close()
    a = arr[0]
    rows, cols = np.indices(a.shape)
    x0 = tr.c + cols.ravel() * CELL
    y1 = tr.f - rows.ravel() * CELL
    cells = gpd.GeoDataFrame(
        {value_name: a.ravel().astype(float), "x": x0, "y": y1},
        geometry=[box(x, y - CELL, x + CELL, y) for x, y in zip(x0, y1)],
        crs=GRID_CRS,
    )
    cells.loc[cells[value_name] == nodata, value_name] = np.nan
    centres = gpd.points_from_xy(cells["x"] + CELL / 2, cells["y"] - CELL / 2, crs=GRID_CRS)
    cells = cells[centres.within(o)].copy()
    cells["cell_id"] = (cells["x"].astype(np.int64).astype(str) + "_" + cells["y"].astype(np.int64).astype(str))
    return cells.set_index("cell_id")[[value_name, "geometry"]]


def buildings_to_cells(buildings, cells, prefix):
    """Built-up area, building count and area-weighted height per cell.

    Footprints are cut by the cell edges. Height is weighted by footprint area.
    GHS-BUILT-H divides by its own built-up surface instead, so the two are
    close but not the same quantity.
    """
    b = buildings[["height", "geometry"]].to_crs(GRID_CRS)
    b = b[b.geometry.is_valid & ~b.geometry.is_empty]
    pieces = gpd.overlay(b.reset_index(names="bid"), cells.reset_index()[["cell_id", "geometry"]],
                         how="intersection", keep_geom_type=True)
    pieces["a"] = pieces.area
    # buildings without a height count for area, but not for the mean height
    pieces["a_h"] = pieces["a"].where(pieces["height"].notna(), 0.0)
    pieces["ha"] = (pieces["height"] * pieces["a"]).fillna(0.0)
    g = pieces.groupby("cell_id")
    out = pd.DataFrame({
        f"{prefix}_area": g["a"].sum(),
        f"{prefix}_count": g["bid"].nunique(),
        f"{prefix}_height": g["ha"].sum() / g["a_h"].sum().replace(0, np.nan),
    })
    return out
