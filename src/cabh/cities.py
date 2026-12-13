"""City outlines and helpers to cut building data to a city."""
import geopandas as gpd

from cabh.config import load_config


def city_outline(city, cfg=None):
    """Urban centre outline (GHS-UCDB R2024A) as a GeoSeries in EPSG:4326."""
    cfg = cfg or load_config()
    b = gpd.read_parquet(cfg["data_dir"] / "interim" / "city_boundaries.parquet")
    return b.loc[b["city"] == city, "geometry"].reset_index(drop=True)


def clip_buildings(paths, outline, height_col, utm_epsg):
    """Read building files, keep buildings whose centre is inside the city.

    Returns a GeoDataFrame in EPSG:4326 with columns: height, area_m2, source_file.
    Only the city's bounding box is read from disk, so big tiles are fine.
    """
    parts = []
    for p in paths:
        g = gpd.read_file(p, bbox=tuple(outline.total_bounds), engine="pyogrio")
        if g.empty:
            continue
        g = g.to_crs(4326)
        g["source_file"] = p.name
        parts.append(g)
    g = gpd.GeoDataFrame(gpd.pd.concat(parts, ignore_index=True), crs=4326)

    # centre inside the outline (computed in metres, not degrees)
    g_utm = g.to_crs(utm_epsg)
    inside = g_utm.representative_point().within(outline.to_crs(utm_epsg).union_all())
    g = g[inside].copy()
    g["area_m2"] = g_utm.loc[inside].area
    g = g.rename(columns={height_col: "height"})
    return g[["height", "area_m2", "source_file", "geometry"]]
