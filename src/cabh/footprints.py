"""Building height from a height-above-ground raster, inside each footprint."""
import numpy as np
import rasterio
from rasterio.features import geometry_mask


def footprint_heights(buildings, ndsm_path, inner_buffer_m=2.0, min_valid=0.8):
    """Median and 90th percentile of nDSM pixels inside each footprint.

    The footprint is shrunk by inner_buffer_m first, so wall edges and
    trees next to the building do not get mixed in.
    buildings must be in the raster's CRS (metres).
    Returns columns: ndsm_median, ndsm_p90, valid_share, n_pixels.
    """
    out = []
    with rasterio.open(ndsm_path) as src:
        for geom in buildings.geometry.buffer(-inner_buffer_m):
            row = dict(ndsm_median=np.nan, ndsm_p90=np.nan, valid_share=0.0, n_pixels=0)
            if geom.is_empty:
                out.append(row)
                continue
            win = rasterio.windows.from_bounds(*geom.bounds, transform=src.transform)
            win = win.round_offsets().round_lengths()
            win = rasterio.windows.Window(win.col_off, win.row_off, max(win.width, 1) + 1, max(win.height, 1) + 1)
            a = src.read(1, window=win, boundless=True, fill_value=src.nodata)
            inside = geometry_mask([geom], a.shape, src.window_transform(win), invert=True, all_touched=False)
            vals = a[inside]
            if vals.size == 0:
                out.append(row)
                continue
            ok = vals != src.nodata
            row["n_pixels"] = int(vals.size)
            row["valid_share"] = ok.mean()
            if row["valid_share"] >= min_valid:
                row["ndsm_median"] = float(np.median(vals[ok]))
                row["ndsm_p90"] = float(np.percentile(vals[ok], 90))
            out.append(row)
    import pandas as pd
    return pd.DataFrame(out, index=buildings.index)
