"""What is the height discrepancy linked to? Two steps.

1. Simple breakdown: mean discrepancy in four equal-size groups of each feature.
2. XGBoost model per city and product that predicts the discrepancy from the
   features, checked with spatial cross-validation (whole 1 km blocks are held
   out, so neighbouring look-alike buildings are not in training and test at the
   same time). Then SHAP to see which features the model leans on.

SHAP shows association, not cause.
No product height, reference height or city name is used as a feature.
"""
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.model_selection import GroupKFold
from xgboost import XGBRegressor

from cabh.config import load_config

cfg = load_config()
d = cfg["data_dir"]
res = d.parent / "results"
FEATURES = ["log_area", "compactness", "elongation", "n_vertices",
            "n_neighbours_100m", "builtup_share_100m", "nn_dist", "slope_deg"]
NICE = {"log_area": "footprint area (log)", "compactness": "compactness", "elongation": "elongation",
        "n_vertices": "outline vertices", "n_neighbours_100m": "neighbours within 100 m",
        "builtup_share_100m": "built-up share within 100 m", "nn_dist": "distance to nearest building",
        "slope_deg": "terrain slope", "outline_osm": "outline from OSM"}

t = gpd.read_parquet(d / "processed" / "geoai" / "buildings.parquet")

# 1. simple breakdown
strata = []
for (city, prod), g in t.groupby(["city", "product"]):
    for f in FEATURES:
        q = pd.qcut(g[f].rank(method="first"), 4, labels=["Q1 (low)", "Q2", "Q3", "Q4 (high)"])
        s = g.groupby(q, observed=True).agg(n=("diff", "size"), mean_diff=("diff", "mean"),
                                            feature_median=(f, "median"))
        for k, r in s.iterrows():
            strata.append({"city": city, "product": prod, "feature": f, "quartile": k, **r.to_dict()})
pd.DataFrame(strata).to_csv(res / "geoai_strata.csv", index=False, float_format="%.2f")

# 2. model + SHAP
scores, importance = [], []
fig, axes = plt.subplots(2, 2, figsize=(11, 8), constrained_layout=True)
for ax, ((city, prod), g) in zip(axes.ravel(), t.groupby(["city", "product"])):
    feats = FEATURES + (["outline_osm"] if prod == "gba" else [])
    X, y, groups = g[feats].values, g["diff"].values, g["block"].values
    pred = np.zeros_like(y)
    base = np.zeros_like(y)
    for tr, te in GroupKFold(n_splits=5).split(X, y, groups):
        m = XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8,
                         colsample_bytree=0.8, random_state=0)
        m.fit(X[tr], y[tr])
        pred[te] = m.predict(X[te])
        base[te] = y[tr].mean()
    r2 = 1 - ((y - pred) ** 2).sum() / ((y - base) ** 2).sum()
    scores.append({"city": city, "product": prod, "n": len(y), "blocks": len(np.unique(groups)),
                   "cv_r2": r2, "cv_mae": np.abs(y - pred).mean(), "baseline_mae": np.abs(y - base).mean()})

    m = XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8,
                     colsample_bytree=0.8, random_state=0).fit(X, y)
    sv = shap.TreeExplainer(m).shap_values(X)
    imp = pd.Series(np.abs(sv).mean(axis=0), index=feats).sort_values()
    for f, v in imp.items():
        importance.append({"city": city, "product": prod, "feature": f, "mean_abs_shap_m": v})
    ax.barh([NICE[f] for f in imp.index], imp.values, color="#2b6a8f")
    ax.set_title(f"{city.capitalize()}, {'GlobalBuildingAtlas' if prod == 'gba' else '3D-GloBFP'}"
                 f"  (CV R² = {r2:.2f})", fontsize=10)
    ax.set_xlabel("mean |SHAP|, m of discrepancy")

fig.suptitle("Which building features go together with the height discrepancy", fontsize=12)
fig.savefig(res / "figures" / "geoai_shap_importance.png", dpi=200)
scores = pd.DataFrame(scores)
scores.to_csv(res / "geoai_cv_scores.csv", index=False, float_format="%.3f")
pd.DataFrame(importance).to_csv(res / "geoai_shap_importance.csv", index=False, float_format="%.3f")
print(scores.round(3).to_string(index=False))
