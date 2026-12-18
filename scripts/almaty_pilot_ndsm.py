"""Almaty pilot areas: Pleiades 2017 point cloud -> DSM, DTM and nDSM at 0.5 m.

Steps per 2 x 2 km area: crop the tile, drop noise, classify ground, height
above ground from a triangulated ground, rasters.

Ground filter: CSF by default. `--ground smrf` writes the same rasters with
SMRF (PDAL defaults) as `<area>_smrf_*.tif`, for almaty_ground_filters.py.
"""
import argparse
import json
import subprocess
from pathlib import Path

import pdal
import yaml

ROOT = Path(__file__).resolve().parents[1]
cfg = yaml.safe_load(open(ROOT / "config.yaml"))
pc = cfg["pleiades_almaty"]
raw = ROOT / cfg["data_dir"] / "raw" / "pleiades_almaty_2017"
out = ROOT / cfg["data_dir"] / "interim" / "pleiades_almaty"
out.mkdir(parents=True, exist_ok=True)
res = pc["dsm_resolution_m"]

ap = argparse.ArgumentParser()
ap.add_argument("areas", nargs="*")
ap.add_argument("--ground", choices=["csf", "smrf"], default="csf")
args = ap.parse_args()
ground = {
    "csf": {"type": "filters.csf", "resolution": 1.0, "rigidness": 3, "threshold": 0.5, "step": 0.65},
    "smrf": {"type": "filters.smrf"},
}[args.ground]
tag = "" if args.ground == "csf" else "smrf_"

for name in args.areas or list(pc["pilots"]):
    p = pc["pilots"][name]
    xmin, ymin, xmax, ymax = p["bounds"]
    bounds = f"([{xmin},{xmax}],[{ymin},{ymax}])"
    crop = out / f"{name}_crop.laz"

    if not crop.exists():
        print(name, "cutting the area out of the tile")
        subprocess.run([
            "pdal", "translate", str(raw / f"{p['tile']}.laz"), str(crop),
            "crop", f"--filters.crop.bounds={bounds}",
        ], check=True)

    gdal = dict(type="writers.gdal", resolution=res, bounds=bounds,
                gdaldriver="GTiff", gdalopts="COMPRESS=DEFLATE,TILED=YES",
                data_type="float32", nodata=-9999)
    stages = [
        str(crop),
        {"type": "filters.assign", "value": ["Classification = 0", "ReturnNumber = 1", "NumberOfReturns = 1"]},
        {"type": "filters.outlier", "method": "statistical", "mean_k": 8, "multiplier": 3.0},
        {"type": "filters.range", "limits": "Classification![7:7]"},
        ground,
        {"type": "filters.hag_delaunay"},
        dict(gdal, filename=str(out / f"{name}_{tag}dsm.tif"), dimension="Z", output_type="max"),
        dict(gdal, filename=str(out / f"{name}_{tag}ndsm.tif"), dimension="HeightAboveGround", output_type="max"),
        {"type": "filters.range", "limits": "Classification[2:2]"},
        dict(gdal, filename=str(out / f"{name}_{tag}dtm.tif"), dimension="Z", output_type="idw",
             resolution=1.0, window_size=10),
    ]
    print(name, args.ground)
    n = pdal.Pipeline(json.dumps(stages)).execute()
    print(name, f"{n:,} points done")
