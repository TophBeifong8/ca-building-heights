import geopandas as gpd
import numpy as np
from shapely.geometry import box

from cabh.matching import match_buildings
from cabh.metrics import discrepancy_stats

UTM = 32643


def gdf(boxes, heights):
    return gpd.GeoDataFrame({"height": heights}, geometry=boxes, crs=UTM)


def test_one_to_one_and_threshold():
    ref = gdf([box(0, 0, 10, 10), box(100, 0, 110, 10), box(200, 0, 210, 10)], [5, 6, 7])
    prod = gdf([
        box(1, 0, 11, 10),      # good match for ref 0 (IoU 0.82)
        box(0, 0, 10, 9),       # also overlaps ref 0, a bit better (IoU 0.9)
        box(105, 0, 115, 10),   # half shifted: IoU 1/3, below 0.5
    ], [4, 8, 9])
    m = match_buildings(ref, prod, UTM)
    assert len(m) == 1
    assert m.iloc[0]["prod_idx"] == 1
    assert np.isclose(m.iloc[0]["iou"], 0.9)


def test_stats_simple():
    s = discrepancy_stats([12, 22, 32], [10, 20, 30])
    assert np.isclose(s["me"], 2) and np.isclose(s["rmse"], 2) and np.isclose(s["nmad"], 0)
    assert np.isclose(s["slope"], 1)
