"""GHSL helpers: which 1000 km tile a place falls in, and downloading tiles."""
from pyproj import Transformer

# GHSL Mollweide tiles start at the top-left corner of this box and are 1000 km wide.
X0, Y0, TILE = -18_041_000, 9_000_000, 1_000_000

_to_moll = Transformer.from_crs(4326, "ESRI:54009", always_xy=True)


def tile_id(lon, lat):
    x, y = _to_moll.transform(lon, lat)
    col = int((x - X0) // TILE) + 1
    row = int((Y0 - y) // TILE) + 1
    return f"R{row}_C{col}"


def anbh_tile_url(base_url, tile):
    name = "GHS_BUILT_H_ANBH_E2018_GLOBE_R2023A_54009_100"
    return f"{base_url}/GHS_BUILT_H_GLOBE_R2023A/{name}/V1-0/tiles/{name}_V1_0_{tile}.zip"


def builts_tile_url(base_url, tile):
    """GHS-BUILT-S 2018 (built-up surface, m2 per 100 m cell), same tiles as ANBH."""
    name = "GHS_BUILT_S_E2018_GLOBE_R2023A_54009_100"
    return f"{base_url}/GHS_BUILT_S_GLOBE_R2023A/{name}/V1-0/tiles/{name}_V1_0_{tile}.zip"
