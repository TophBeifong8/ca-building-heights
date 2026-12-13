"""Pick the six cities from the GHSL Urban Centre Database (R2024A)."""
import zipfile

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

from cabh.config import load_config

cfg = load_config()
raw = cfg["data_dir"] / "raw" / "ghsl"
gpkg = raw / "ucdb" / "GHS_UCDB_GLOBE_R2024A.gpkg"
if not gpkg.exists():
    with zipfile.ZipFile(raw / "GHS_UCDB_GLOBE_R2024A_V1_2.zip") as z:
        z.extract("GHS_UCDB_GLOBE_R2024A.gpkg", raw / "ucdb")

ucdb = gpd.read_file(gpkg, layer="GHSL_UCDB_THEME_GENERAL_CHARACTERISTICS_GLOBE_R2024A", columns=[])
rows = []
for name, c in cfg["cities"].items():
    centre = gpd.GeoSeries([Point(c["lon"], c["lat"])], crs=4326).to_crs(ucdb.crs).iloc[0]
    hit = ucdb[ucdb.contains(centre)]
    assert len(hit) == 1, f"{name}: expected one urban centre, found {len(hit)}"
    rows.append(hit.assign(city=name))

out = gpd.GeoDataFrame(pd.concat(rows), crs=ucdb.crs).to_crs(4326)[["city", "geometry"]]
path = cfg["data_dir"] / "interim" / "city_boundaries.parquet"
path.parent.mkdir(parents=True, exist_ok=True)
out.to_parquet(path)
print(out.assign(area_km2=out.to_crs("ESRI:54009").area / 1e6).drop(columns="geometry"))
