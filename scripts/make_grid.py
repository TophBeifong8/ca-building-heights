"""Put all products on the GHSL 100 m grid, for all six cities.

Per cell: GHS-BUILT-H height, and for GlobalBuildingAtlas and 3D-GloBFP the
built-up area, building count and area-weighted height. GHS-BUILT-S built-up
area is added if the tiles are there.

Writes data/processed/grid/<city>.parquet
"""
import sys

import geopandas as gpd

from cabh.cities import city_outline
from cabh.config import load_config
from cabh.grid import buildings_to_cells, city_cells

cfg = load_config()
d = cfg["data_dir"]
out = d / "processed" / "grid"
out.mkdir(parents=True, exist_ok=True)
anbh = sorted((d / "raw" / "ghsl" / "anbh").glob("*.tif"))
builts = sorted((d / "raw" / "ghsl" / "builts").glob("*.tif"))

for city in sys.argv[1:] or list(cfg["cities"]):
    outline = city_outline(city, cfg)
    cells = city_cells(outline, anbh, "ghs_height")
    if builts:
        cells = cells.join(city_cells(outline, builts, "ghs_area")[["ghs_area"]])
    for name in ["gba", "globfp"]:
        b = gpd.read_parquet(d / "interim" / name / f"{city}.parquet")
        cells = cells.join(buildings_to_cells(b, cells, name))
    for name in ["gba", "globfp"]:
        cells[f"{name}_area"] = cells[f"{name}_area"].fillna(0)
        cells[f"{name}_count"] = cells[f"{name}_count"].fillna(0).astype(int)
    cells["city"] = city
    cells.to_parquet(out / f"{city}.parquet")
    print(f"{city:9s} {len(cells):7,d} cells, with GHS height > 0: {(cells['ghs_height'] > 0).sum():,}")
