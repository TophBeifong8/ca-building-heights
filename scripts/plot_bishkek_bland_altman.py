"""Bland-Altman plots for Bishkek: difference against mean height, one panel per product."""
import matplotlib.pyplot as plt
import pandas as pd

from cabh.config import load_config

cfg = load_config()
d = cfg["data_dir"] / "processed" / "bishkek"
names = {"gba": "GlobalBuildingAtlas", "globfp": "3D-GloBFP"}

fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True, constrained_layout=True)
for ax, (key, title) in zip(axes, names.items()):
    m = pd.read_parquet(d / f"matches_{key}.parquet")
    mean = (m["prod_height"] + m["ref_height"]) / 2
    diff = m["diff"]
    ax.hexbin(mean, diff, gridsize=60, bins="log", cmap="Greys", mincnt=1, extent=(0, 50, -40, 30))
    bias, sd = diff.mean(), diff.std()
    for y, style in [(bias, "-"), (bias + 1.96 * sd, "--"), (bias - 1.96 * sd, "--")]:
        ax.axhline(y, color="#b3541e", ls=style, lw=1.2)
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title(f"{title}  (n = {len(m):,})", fontsize=11)
    ax.set_xlabel("mean of product and reference height, m")
    ax.text(49, bias + 1, f"bias {bias:+.1f} m", ha="right", color="#b3541e", fontsize=9)
    ax.text(49, bias + 1.96 * sd + 1, "±1.96 SD (spread only)", ha="right", color="#b3541e", fontsize=8)
    outside = (~(mean.between(0, 50) & diff.between(-40, 30))).sum()
    if outside:
        ax.text(49, -40 + 2, f"{outside} buildings outside the plot", ha="right", fontsize=8)
    ax.set_xlim(0, 50)
    ax.set_ylim(-40, 30)
axes[0].set_ylabel("product minus reference, m")
fig.suptitle("Bishkek, matched buildings vs WorldView-2 2019 reference", fontsize=12)
out = cfg["data_dir"].parent / "results" / "figures" / "bishkek_bland_altman.png"
fig.savefig(out, dpi=200)
print(out)
