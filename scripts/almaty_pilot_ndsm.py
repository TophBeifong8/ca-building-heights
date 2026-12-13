"""Almaty pilot areas: from the Pleiades 2017 point cloud to height above ground.

Run with the PDAL environment (PDAL is easiest to install with conda).

For each 2 x 2 km pilot area:
1. cut the area out of the 6 km tile (streaming, so the big tile never sits in memory)
2. remove noise points (statistical outlier filter)
3. find ground points with the cloth simulation filter (CSF). I tried SMRF first,
   but in the dense centre it took several flat roofs as ground; CSF did best
   against the field-measured buildings (see notes in results/).
4. height above ground (HAG) for every point, from a triangulated ground surface
5. rasters at 0.5 m: DSM (highest point), DTM (ground) and nDSM (highest HAG)

The vertical datum of this point cloud is "unknown" in the metadata. HAG is a
difference of two heights from the same cloud, so the datum cancels out here.
"""
import json
import subprocess
import sys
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

names = sys.argv[1:] or list(pc["pilots"])
for name in names:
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
        {"type": "filters.assign", "value": "Classification = 0"},
        {"type": "filters.outlier", "method": "statistical", "mean_k": 8, "multiplier": 3.0},
        {"type": "filters.range", "limits": "Classification![7:7]"},
        {"type": "filters.csf", "resolution": 1.0, "rigidness": 3, "threshold": 0.5, "step": 0.65},
        {"type": "filters.hag_delaunay"},
        {"type": "writers.las", "filename": str(out / f"{name}_classified.laz"),
         "extra_dims": "HeightAboveGround=float32"},
        dict(gdal, filename=str(out / f"{name}_dsm.tif"), dimension="Z", output_type="max"),
        dict(gdal, filename=str(out / f"{name}_ndsm.tif"), dimension="HeightAboveGround", output_type="max"),
        {"type": "filters.range", "limits": "Classification[2:2]"},
        dict(gdal, filename=str(out / f"{name}_dtm.tif"), dimension="Z", output_type="idw",
             resolution=1.0, window_size=10),
    ]
    print(name, "ground, height above ground, rasters")
    n = pdal.Pipeline(json.dumps(stages)).execute()
    print(name, f"{n:,} points done")
