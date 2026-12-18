import geopandas as gpd
import numpy as np
from shapely.geometry import box

from cabh.grid import GRID_CRS, buildings_to_cells


def test_building_without_height_is_left_out_of_mean():
    cells = gpd.GeoDataFrame({"cell_id": ["c"]}, geometry=[box(0, 0, 100, 100)], crs=GRID_CRS).set_index("cell_id")
    b = gpd.GeoDataFrame({"height": [10.0, np.nan]},
                         geometry=[box(10, 10, 30, 30), box(50, 50, 70, 70)], crs=GRID_CRS)
    out = buildings_to_cells(b, cells, "p")
    assert np.isclose(out.loc["c", "p_height"], 10.0)
    assert np.isclose(out.loc["c", "p_area"], 800.0)      # both still count as built-up
    assert out.loc["c", "p_count"] == 2
