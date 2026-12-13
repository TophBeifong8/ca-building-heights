from cabh.config import load_config, utm_zone_epsg
from cabh.ghsl import tile_id


def test_utm_zone_in_config_matches_city_centre():
    for name, c in load_config()["cities"].items():
        assert c["utm_epsg"] == utm_zone_epsg(c["lon"], c["lat"]), name


def test_every_city_has_its_ghsl_tile():
    cfg = load_config()
    for name, c in cfg["cities"].items():
        assert tile_id(c["lon"], c["lat"]) in cfg["ghsl"]["anbh_tiles"], name


def test_tile_id_known_case():
    # Almaty centre lies in tile R4_C25 (checked against the downloaded tile bounds)
    assert tile_id(76.93, 43.25) == "R4_C25"


def test_interim_files_are_in_wgs84():
    # every file in data/interim must be stored in EPSG:4326 (see config.yaml)
    import geopandas as gpd
    import pytest

    files = list((load_config()["data_dir"] / "interim").rglob("*.parquet"))
    if not files:
        pytest.skip("no data downloaded yet")
    for f in files:
        assert gpd.read_parquet(f).crs.to_epsg() == 4326, f.name
