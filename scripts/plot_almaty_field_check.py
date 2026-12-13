"""Almaty: 15 field-measured buildings against the Pleiades nDSM and the two products."""
import matplotlib.pyplot as plt
import pandas as pd

from cabh.config import load_config

cfg = load_config()
root = cfg["data_dir"].parent
t = pd.read_csv(root / "results" / "almaty_field_check.csv")
x = t["field_height_base"]

fig, ax = plt.subplots(figsize=(5.6, 5.2), constrained_layout=True)
ax.plot([0, 110], [0, 110], color="black", lw=0.8)
for col, label, color, m in [("ndsm_p90", "Pleiades 2017 nDSM", "#2b6a8f", "o"),
                             ("gba_height", "GlobalBuildingAtlas", "#b3541e", "s"),
                             ("globfp_height", "3D-GloBFP", "#6b8e3a", "^")]:
    ax.scatter(x, t[col], label=label, color=color, marker=m, s=36, alpha=0.9)
ax.set_xlim(0, 110)
ax.set_ylim(0, 110)
ax.set_aspect("equal")
ax.set_xlabel("field height (roof minus ground at the building), m")
ax.set_ylabel("estimated height, m")
ax.set_title("Almaty, 15 buildings measured in the field", fontsize=11)
ax.legend(frameon=False, loc="upper left")
out = root / "results" / "figures" / "almaty_field_check.png"
fig.savefig(out, dpi=200)
print(out)
