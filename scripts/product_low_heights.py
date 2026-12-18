"""Share of buildings with an almost zero height in each product and city.

Needs clip_gba.py and clip_globfp.py. Writes results/product_low_heights.csv
"""
import pandas as pd

from cabh.config import load_config

cfg = load_config()
d = cfg["data_dir"]
rows = []
for prod in ["gba", "globfp"]:
    for city in cfg["cities"]:
        g = pd.read_parquet(d / "interim" / prod / f"{city}.parquet", columns=["height", "area_m2"])
        h, a = g["height"], g["area_m2"]
        rows.append({"product": prod, "city": city, "n": len(g), "no_height": int(h.isna().sum()),
                     "under_1m": (h < 1).mean(), "under_2m": (h < 2).mean(),
                     "area_under_2m": a[h < 2].sum() / a.sum(), "median_height": h.median()})
out = pd.DataFrame(rows)
out.to_csv(d.parent / "results" / "product_low_heights.csv", index=False, float_format="%.3f")
print(out.round(3).to_string(index=False))
