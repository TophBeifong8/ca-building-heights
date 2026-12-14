"""Download GlobalBuildingAtlas and 3D-GloBFP tiles for the six cities.

GlobalBuildingAtlas (Hugging Face, zhu-xlab):
  - LoD1 json with heights     -> data/raw/gba/<tile>.json
  - outlines (Google, MS, own) -> data/raw/gba/Polygon/<tile>.geojson
  - outlines from OSM          -> data/raw/gba/ODbLPolygon/<tile>.geojson
3D-GloBFP v4 (figshare)        -> data/raw/globfp/shp/
About 15 GB in total.
"""
import zipfile

from cabh.config import load_config
from cabh.download import download

cfg = load_config()
raw = cfg["data_dir"] / "raw"
hf = cfg["gba"]["hf_base"]

for city, rt in cfg["gba"]["tiles"].items():
    region, tile = rt.split("/")
    print("GlobalBuildingAtlas", city, tile)
    download(f"{hf}/GBA.LoD1/resolve/main/LoD1/{region}/{tile}.json", raw / "gba" / f"{tile}.json")
    download(f"{hf}/GBA.LoD1/resolve/main/Polygon/{region}/{tile}.geojson", raw / "gba" / "Polygon" / f"{tile}.geojson")
    download(f"{hf}/GBA.ODbLPolygon/resolve/main/{region}/{tile}.geojson",
             raw / "gba" / "ODbLPolygon" / f"{tile}.geojson")

for fid in cfg["globfp"]["figshare_files"]:
    print("3D-GloBFP file", fid)
    z = download(f"https://ndownloader.figshare.com/files/{fid}", raw / "globfp" / f"tile_{fid}.zip")
    with zipfile.ZipFile(z) as f:
        for n in f.namelist():
            if not n.endswith("/"):
                target = raw / "globfp" / "shp" / n.split("/")[-1]
                if not target.exists():
                    target.write_bytes(f.read(n))
print("done")
