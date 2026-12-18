"""Watson et al. (2022) WorldView-2 buildings (10 Oct 2019) as one file.

Reference height = Zmedian, the median height inside the outline.
"""
import geopandas as gpd

from cabh.config import load_config

cfg = load_config()
src = cfg["data_dir"] / "raw" / "watson2022"
wv2 = gpd.read_file(next(src.rglob("wv2_buildings_heights.shp")), engine="pyogrio")
assert wv2.crs.to_epsg() == 32643, "expected UTM 43N"

ref = wv2.rename(columns={"Zmedian": "height", "Confidence": "confidence"})
ref["area_m2"] = ref.area
ref = ref[["height", "confidence", "area_m2", "geometry"]].to_crs(4326)

out = cfg["data_dir"] / "interim" / "reference" / "bishkek_wv2_2019.parquet"
out.parent.mkdir(parents=True, exist_ok=True)
ref.to_parquet(out)
print(f"{len(ref):,} buildings, median height {ref['height'].median():.1f} m")
