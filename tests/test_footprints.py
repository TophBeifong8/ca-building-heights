import geopandas as gpd
import numpy as np
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box

from cabh.footprints import footprint_heights


def test_flat_roof(tmp_path):
    a = np.zeros((40, 40), "float32")
    a[10:30, 10:30] = 12.0          # a 10 x 10 m roof at 12 m, 0.5 m pixels
    f = tmp_path / "ndsm.tif"
    with rasterio.open(f, "w", driver="GTiff", width=40, height=40, count=1, dtype="float32",
                       crs="EPSG:32643", transform=from_origin(0, 20, 0.5, 0.5), nodata=-9999) as dst:
        dst.write(a, 1)
    b = gpd.GeoDataFrame(geometry=[box(5, 5, 15, 15)], crs=32643)
    h = footprint_heights(b, f, inner_buffer_m=2.0)
    assert h.loc[0, "ndsm_median"] == 12.0
