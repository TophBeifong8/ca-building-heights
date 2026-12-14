"""Download the Almaty Pleiades 2017 point cloud tile and Copernicus DEM 30 m tiles."""
from cabh.config import load_config
from cabh.download import download

cfg = load_config()
raw = cfg["data_dir"] / "raw"
pc = cfg["pleiades_almaty"]

for tile in sorted({p["tile"] for p in pc["pilots"].values()}):
    print("Pleiades tile", tile, "(about 1.3 GB)")
    download(pc["tile_url"].format(tile=tile), raw / "pleiades_almaty_2017" / f"{tile}.laz")

for t in cfg["copdem_tiles"]:
    n = f"Copernicus_DSM_COG_10_{t}_DEM"
    print("Copernicus DEM", t)
    download(f"https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif", raw / "copdem" / f"{n}.tif")
print("done")
