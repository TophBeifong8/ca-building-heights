"""Cut GlobalBuildingAtlas buildings to each city and attach their heights.

GBA ships outlines and heights separately:
- outlines: Polygon/ (Google, CLSM or their own) and ODbLPolygon/ (OpenStreetMap)
- heights: LoD1/*.json, a dictionary  source + id + region -> {height, var}
Files are in EPSG:3857 (see their README).
"""
import ijson

from cabh.cities import city_outline, clip_buildings
from cabh.config import load_config

# which 5x5 degree tile each city is in (from representative/lod1.geojson)
TILES = {
    "almaty": "e075_n45_e080_n40",
    "astana": "e070_n55_e075_n50",
    "tashkent": "e065_n45_e070_n40",
    "bishkek": "e070_n45_e075_n40",
    "dushanbe": "e065_n40_e070_n35",
    "ashgabat": "e055_n40_e060_n35",
}

cfg = load_config()
raw = cfg["data_dir"] / "raw" / "gba"
out_dir = cfg["data_dir"] / "interim" / "gba"
out_dir.mkdir(parents=True, exist_ok=True)

for name, c in cfg["cities"].items():
    tile = TILES[name]
    paths = [raw / "Polygon" / f"{tile}.geojson", raw / "ODbLPolygon" / f"{tile}.geojson"]
    g = clip_buildings(paths, city_outline(name, cfg), None, c["utm_epsg"],
                       keep=("source", "id", "region"))
    g["key"] = g["source"] + g["id"] + g["region"]

    # read only the heights we need from the big json file
    wanted = set(g["key"])
    heights, var = {}, {}
    with open(raw / f"{tile}.json", "rb") as f:
        for k, v in ijson.kvitems(f, ""):
            if k in wanted:
                heights[k] = float(v["height"]) if v.get("height") is not None else None
                var[k] = float(v["var"]) if v.get("var") is not None else None
    g["height"] = g["key"].map(heights)
    g["height_var"] = g["key"].map(var)

    g = g.drop(columns=["key"])
    g.to_parquet(out_dir / f"{name}.parquet")
    print(f"{name}: {len(g):,} buildings, {g['height'].notna().mean():.0%} with height, "
          f"median {g['height'].median():.1f} m, OSM outlines {(g['source'] == 'osm').mean():.0%}")
