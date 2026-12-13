"""Cut 3D-GloBFP buildings to each city and save as GeoParquet."""
from cabh.cities import city_outline, clip_buildings
from cabh.config import load_config

cfg = load_config()
shp = sorted((cfg["data_dir"] / "raw" / "globfp" / "shp").glob("*.shp"))
out_dir = cfg["data_dir"] / "interim" / "globfp"
out_dir.mkdir(parents=True, exist_ok=True)

for name, c in cfg["cities"].items():
    g = clip_buildings(shp, city_outline(name, cfg), "Height", c["utm_epsg"])
    g.to_parquet(out_dir / f"{name}.parquet")
    print(f"{name}: {len(g):,} buildings, median height {g['height'].median():.1f} m")
