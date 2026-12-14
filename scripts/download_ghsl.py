"""Download GHS-BUILT-H (ANBH 2018) tiles and the Urban Centre Database."""
import zipfile

from cabh.config import load_config
from cabh.download import download
from cabh.ghsl import anbh_tile_url, builts_tile_url

cfg = load_config()
base = cfg["ghsl"]["base_url"]
out = cfg["data_dir"] / "raw" / "ghsl"

for tile in cfg["ghsl"]["anbh_tiles"]:
    z = download(anbh_tile_url(base, tile), out / f"anbh_{tile}.zip")
    with zipfile.ZipFile(z) as f:
        f.extractall(out / "anbh", members=[n for n in f.namelist() if n.endswith(".tif")])
    # GHS-BUILT-S (built-up area) is optional: the JRC server is sometimes too slow for it
    try:
        z = download(builts_tile_url(base, tile), out / f"builts_{tile}.zip")
        with zipfile.ZipFile(z) as f:
            f.extractall(out / "builts", members=[n for n in f.namelist() if n.endswith(".tif")])
    except Exception as e:
        print("GHS-BUILT-S skipped:", e)

ucdb = f"{base}/GHS_UCDB_GLOBE_R2024A/GHS_UCDB_GLOBE_R2024A/V1-2/GHS_UCDB_GLOBE_R2024A_V1_2.zip"
z = download(ucdb, out / "GHS_UCDB_GLOBE_R2024A_V1_2.zip")
with zipfile.ZipFile(z) as f:
    f.extractall(out / "ucdb")
print("done:", out)
