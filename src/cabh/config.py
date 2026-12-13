from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config(path=ROOT / "config.yaml"):
    with open(path) as f:
        cfg = yaml.safe_load(f)
    cfg["data_dir"] = ROOT / cfg["data_dir"]
    return cfg


def utm_zone_epsg(lon, lat):
    """EPSG code of the WGS 84 UTM zone for a point."""
    zone = int((lon + 180) // 6) + 1
    return (32600 if lat >= 0 else 32700) + zone
