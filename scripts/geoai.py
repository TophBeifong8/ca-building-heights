"""What goes together with the height discrepancy?

1. Mean discrepancy in four equal-size groups of each feature.
2. XGBoost per city and product, spatial cross-validation (1 km blocks held out).
   SHAP is computed on the held-out buildings of each fold.
   Score: out-of-sample skill against a baseline that predicts the mean of the
   training folds, 1 - SSE(model) / SSE(baseline). It is close to R² but not the
   same; the usual R² (against the mean of all buildings) is saved too.
   Models with a skill under 0.05 are reported, but their SHAP is not shown
   and is marked in the SHAP table.

No product height, reference height or city name is used as a feature.
SHAP shows association, not cause.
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

# 2. model + SHAP on held-out folds
MIN_R2 = 0.05
params = dict(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
              random_state=0)
scores, importance, panels = [], [], []
for (city, prod), g in t.groupby(["city", "product"]):
    feats = FEATURES + (["outline_osm"] if prod == "gba" else [])
    X, y, groups = g[feats].values, g["diff"].values, g["block"].values
    pred, base = np.zeros_like(y), np.zeros_like(y)
    sv = np.zeros_like(X, dtype=float)
    for tr, te in GroupKFold(n_splits=5).split(X, y, groups):
        m = XGBRegressor(**params).fit(X[tr], y[tr])
        pred[te] = m.predict(X[te])
        base[te] = y[tr].mean()
        sv[te] = shap.TreeExplainer(m).shap_values(X[te])
    r2 = 1 - ((y - pred) ** 2).sum() / ((y - base) ** 2).sum()
    r2_usual = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    scores.append({"city": city, "product": prod, "n": len(y), "blocks": len(np.unique(groups)),
                   "skill_vs_train_mean": r2, "r2_vs_overall_mean": r2_usual,
                   "cv_mae": np.abs(y - pred).mean(), "baseline_mae": np.abs(y - base).mean(),
                   "shap_shown": r2 >= MIN_R2})
    imp = pd.Series(np.abs(sv).mean(axis=0), index=feats).sort_values()
    for f, v in imp.items():
        importance.append({"city": city, "product": prod, "feature": f, "mean_abs_shap_m": v,
                           "model_beats_baseline": r2 >= MIN_R2})
    panels.append((city, prod, r2, imp))

fig, axes = plt.subplots(2, 2, figsize=(11, 8), constrained_layout=True)
for ax, (city, prod, r2, imp) in zip(axes.ravel(), panels):
    name = "GlobalBuildingAtlas" if prod == "gba" else "3D-GloBFP"
    ax.set_title(f"{city.capitalize()}, {name}\n(skill vs training mean = {r2:.2f})", fontsize=10)
    if r2 < MIN_R2:
        ax.text(0.5, 0.5, "the model does not beat the baseline,\nso its SHAP values are not shown",
                ha="center", va="center", transform=ax.transAxes, fontsize=10, color="#555555")
        ax.set_xticks([])
        ax.set_yticks([])
        continue
    ax.barh([NICE[f] for f in imp.index], imp.values, color="#2b6a8f")
    ax.set_xlabel("mean |SHAP| on held-out blocks, m of discrepancy")

fig.suptitle("Which building features go together with the height discrepancy", fontsize=12)
fig.savefig(res / "figures" / "geoai_shap_importance.png", dpi=200)
scores = pd.DataFrame(scores)
scores.to_csv(res / "geoai_cv_scores.csv", index=False, float_format="%.3f")
pd.DataFrame(importance).to_csv(res / "geoai_shap_importance.csv", index=False, float_format="%.3f")
print(scores.round(3).to_string(index=False))
