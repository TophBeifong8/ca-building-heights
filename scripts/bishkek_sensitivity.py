"""Bishkek: do the main numbers hold if I change the choices behind them?

Three checks, all on the same buildings as bishkek_benchmark.py:
1. Height classes by the mean of product and reference height, not by the
   reference alone. Classes set by the reference can make the trend with
   height look stronger than it is, because the reference has errors too.
2. Only reference buildings with high detection confidence (top half).
3. Softer matching (IoU >= 0.3 instead of 0.5), which keeps more of the
   joined and complex buildings that the strict matching leaves out.

Needs the matches_*.parquet files written by bishkek_benchmark.py.
Writes results/bishkek_sensitivity.csv
"""
import geopandas as gpd
import numpy as np
import pandas as pd

from cabh.config import load_config

HEIGHT_CLASSES = [0, 6, 15, 30, np.inf]
CLASS_NAMES = ["<6 m", "6-15 m", "15-30 m", ">30 m"]

cfg = load_config()
d = cfg["data_dir"]
res = d.parent / "results"

ref = gpd.read_parquet(d / "interim" / "reference" / "bishkek_wv2_2019.parquet")
conf_cut = ref["confidence"].median()
print(f"reference confidence: median {conf_cut:.3f}")


def by_class(m, cls_height, check):
    m = m.assign(cls=pd.cut(cls_height, HEIGHT_CLASSES, labels=CLASS_NAMES, right=False))
    rows = [{"check": check, "height_class": "all", "n": len(m), "me": m["diff"].mean(),
             "median": m["diff"].median()}]
    for c, g in m.groupby("cls", observed=True):
        rows.append({"check": check, "height_class": c, "n": len(g), "me": g["diff"].mean(),
                     "median": g["diff"].median()})
    return rows


out = []
for name in ["gba", "globfp"]:
    m = pd.read_parquet(d / "processed" / "bishkek" / f"matches_{name}.parquet")
    m["diff"] = m["prod_height"] - m["ref_height"]
    mean_h = (m["prod_height"] + m["ref_height"]) / 2
    m["confidence"] = ref.loc[m["ref_idx"], "confidence"].values

    rows = by_class(m, m["ref_height"], "as in README: classes by reference height")
    rows += by_class(m, mean_h, "classes by mean of both heights")
    hi = m[m["confidence"] >= conf_cut]
    rows += by_class(hi, hi["ref_height"], "only high-confidence reference buildings")

    soft = pd.read_parquet(d / "processed" / "bishkek" / f"matches_soft_{name}.parquet")
    soft["diff"] = soft["prod_height"] - soft["ref_height"]
    soft = soft.dropna(subset=["diff"])
    rows += by_class(soft, soft["ref_height"], "softer matching, IoU >= 0.3")

    for r in rows:
        r["product"] = name
    out += rows

out = pd.DataFrame(out)[["product", "check", "height_class", "n", "me", "median"]]
out.to_csv(res / "bishkek_sensitivity.csv", index=False, float_format="%.2f")
pd.set_option("display.width", 200)
print(out.round(2).to_string(index=False))
