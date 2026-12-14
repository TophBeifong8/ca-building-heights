"""Median height of each product per city, on the same comparable 100 m cells."""
import matplotlib.pyplot as plt
import pandas as pd

from cabh.config import load_config

cfg = load_config()
root = cfg["data_dir"].parent
m = pd.read_csv(root / "results" / "grid_cells_by_city.csv")
m = m.sort_values("median_globfp")
names = {"median_gba": ("GlobalBuildingAtlas", "#b3541e", "s"),
         "median_ghs": ("GHS-BUILT-H", "#555555", "D"),
         "median_globfp": ("3D-GloBFP", "#6b8e3a", "^")}

fig, ax = plt.subplots(figsize=(7, 3.8), constrained_layout=True)
y = range(len(m))
for _, r in m.reset_index(drop=True).iterrows():
    ax.plot([r["median_gba"], r["median_globfp"]], [_, _], color="#cccccc", lw=2, zorder=1)
for col, (label, color, marker) in names.items():
    ax.scatter(m[col], y, label=label, color=color, marker=marker, s=50, zorder=2)
ax.set_yticks(list(y), [f"{c.capitalize()}  ({n:,} cells)" for c, n in zip(m["city"], m["comparable"])])
ax.set_xlabel("median building height in comparable 100 m cells, m")
ax.set_xlim(0, 20)
ax.legend(frameon=False, loc="lower right", fontsize=9)
ax.set_title("Three global products, six Central Asian cities", fontsize=11)
out = root / "results" / "figures" / "grid_medians_by_city.png"
fig.savefig(out, dpi=200)
print(out)
