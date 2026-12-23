"""Bland-Altman plots for the Almaty pilots, buildings without the low flag."""
import geopandas as gpd
import matplotlib.pyplot as plt

from cabh.config import load_config

cfg = load_config()
b = gpd.read_parquet(cfg["data_dir"] / "processed" / "almaty" / "pilot_buildings.parquet")
b = b[b["ref_height"].notna() & ~b["low"]]
names = {"gba": "GlobalBuildingAtlas", "globfp": "3D-GloBFP"}

fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True, constrained_layout=True)
for ax, (key, title) in zip(axes, names.items()):
    m = b[b["product"] == key]
    mean = (m["height"] + m["ref_height"]) / 2
    diff = m["diff"]
    ax.hexbin(mean, diff, gridsize=60, bins="log", cmap="Greys", mincnt=1, extent=(0, 80, -60, 50))
    bias, sd = diff.mean(), diff.std()
    for y, style in [(bias, "-"), (bias + 1.96 * sd, "--"), (bias - 1.96 * sd, "--")]:
        ax.axhline(y, color="#b3541e", ls=style, lw=1.2)
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title(f"{title}  (n = {len(m):,})", fontsize=11)
    ax.set_xlabel("mean of product and reference height, m")
    ax.text(79, bias + 2, f"bias {bias:+.1f} m", ha="right", color="#b3541e", fontsize=9)
    ax.text(79, bias + 1.96 * sd + 2, "±1.96 SD (spread only)", ha="right", color="#b3541e", fontsize=8)
    outside = (~(mean.between(0, 80) & diff.between(-60, 50))).sum()
    if outside:
        ax.text(79, -60 + 4, f"{outside} buildings outside the plot", ha="right", fontsize=8)
    ax.set_xlim(0, 80)
    ax.set_ylim(-60, 50)
axes[0].set_ylabel("product minus reference, m")
fig.suptitle("Almaty pilot areas, product vs Pleiades 2017 nDSM", fontsize=12)
out = cfg["data_dir"].parent / "results" / "figures" / "almaty_bland_altman.png"
fig.savefig(out, dpi=200)
print(out)
