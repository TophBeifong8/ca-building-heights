"""Maps on the 100 m grid.

1. Six cities: GlobalBuildingAtlas minus 3D-GloBFP in comparable cells.
2. Bishkek: each product minus the WorldView-2 reference.
Blue = product lower, red = product higher, grey = about the same.
Beige cells have buildings but are not comparable (the products see
different amounts of building there).
"""
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

from cabh.config import load_config
from cabh.grid import buildings_to_cells

cfg = load_config()
d = cfg["data_dir"]
th = cfg["thresholds"]
figs = d.parent / "results" / "figures"
CMAP = LinearSegmentedColormap.from_list("div", ["#1a5fb4", "#257de0", "#efefef", "#ec4647", "#b3261e"])
NOT_COMPARABLE = "#d6cfbd"   # beige, so it is not mixed up with the grey "no difference"
CELL_AREA = 100 * 100


def comparable(c):
    a1, a2 = c["gba_area"], c["globfp_area"]
    return ((a1 / CELL_AREA >= th["min_builtup_share"]) & (a2 / CELL_AREA >= th["min_builtup_share"])
            & ((a1 - a2).abs() / np.maximum(a1, a2) <= th["max_builtup_area_diff"])
            & c["gba_height"].notna() & c["globfp_height"].notna())


def scalebar(ax, km=5):
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    x, y = x0 + 0.05 * (x1 - x0), y0 + 0.05 * (y1 - y0)
    ax.plot([x, x + km * 1000], [y, y], color="#333333", lw=2)
    ax.text(x + km * 500, y + 0.02 * (y1 - y0), f"{km} km", ha="center", fontsize=8, color="#333333")


# 1. six cities
norm = TwoSlopeNorm(vmin=-20, vcenter=0, vmax=20)
fig, axes = plt.subplots(2, 3, figsize=(13, 9), constrained_layout=True)
for ax, city in zip(axes.ravel(), cfg["cities"]):
    c = gpd.read_parquet(d / "processed" / "grid" / f"{city}.parquet")
    utm = cfg["cities"][city]["utm_epsg"]
    c = c.to_crs(utm)
    ok = comparable(c)
    c[(c["gba_area"] > 0) & ~ok].plot(ax=ax, color=NOT_COMPARABLE, linewidth=0)
    s = c[ok].copy()
    s["diff"] = s["gba_height"] - s["globfp_height"]
    s.plot(ax=ax, column="diff", cmap=CMAP, norm=norm, linewidth=0)
    ax.set_title(f"{city.capitalize()}   median {s['diff'].median():+.1f} m", fontsize=11)
    ax.set_axis_off()
    scalebar(ax)
sm = plt.cm.ScalarMappable(cmap=CMAP, norm=norm)
cb = fig.colorbar(sm, ax=axes, shrink=0.5, orientation="horizontal", pad=0.02, extend="both")
cb.set_label("GlobalBuildingAtlas minus 3D-GloBFP, m  (blue: GBA lower, red: GBA higher; beige: not comparable)")
fig.suptitle("Where the two building-level products disagree, 100 m cells", fontsize=13)
fig.savefig(figs / "map_grid_gba_minus_globfp.png", dpi=200)
plt.close(fig)

# 2. Bishkek against the reference
city = "bishkek"
utm = cfg["cities"][city]["utm_epsg"]
c = gpd.read_parquet(d / "processed" / "grid" / f"{city}.parquet")
ref = gpd.read_parquet(d / "interim" / "reference" / "bishkek_wv2_2019.parquet")
wv2 = gpd.read_file(d / "raw" / "watson2022" / "ex" / "wv2_buildings_all.shp")
hull = wv2.to_crs(c.crs).union_all().convex_hull
c = c[c.geometry.within(hull)]
c = c.join(buildings_to_cells(ref, c, "ref")).to_crs(utm)
ok = (c["ref_area"] / CELL_AREA >= th["min_builtup_share"]) & (c["ghs_height"] > 0)
norm = TwoSlopeNorm(vmin=-15, vcenter=0, vmax=15)
fig, axes = plt.subplots(1, 3, figsize=(14, 5.2), constrained_layout=True)
for ax, (col, title) in zip(axes, [("gba_height", "GlobalBuildingAtlas"), ("ghs_height", "GHS-BUILT-H"),
                                   ("globfp_height", "3D-GloBFP")]):
    c[(c["ref_area"] > 0) & ~ok].plot(ax=ax, color=NOT_COMPARABLE, linewidth=0)
    s = c[ok & c[col].notna()].copy()
    s["diff"] = s[col] - s["ref_height"]
    s.plot(ax=ax, column="diff", cmap=CMAP, norm=norm, linewidth=0)
    ax.set_title(f"{title}   median {s['diff'].median():+.1f} m", fontsize=11)
    ax.set_axis_off()
    scalebar(ax, 2)
sm = plt.cm.ScalarMappable(cmap=CMAP, norm=norm)
cb = fig.colorbar(sm, ax=axes, shrink=0.5, orientation="horizontal", pad=0.03, extend="both")
cb.set_label("product minus WorldView-2 2019 reference, m  (blue: lower, red: higher)")
fig.suptitle("Bishkek, 100 m cells, three products against the reference", fontsize=13)
fig.savefig(figs / "map_bishkek_vs_reference.png", dpi=200)
print("done")
