"""Maps on the 100 m grid.

1. Six cities, one map per product pair (GBA - 3D-GloBFP, GBA - GHS-BUILT-H,
   3D-GloBFP - GHS-BUILT-H), on the same comparable cells as grid_agreement.py.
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
            & c["gba_height"].notna() & c["globfp_height"].notna() & (c["ghs_height"] > 0))


def scalebar(ax, km=5):
    """Add empty space under the city and put the scale bar there."""
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    pad = 0.08 * (y1 - y0)
    ax.set_ylim(y0 - pad, y1)
    x, y = x0 + 0.02 * (x1 - x0), y0 - 0.7 * pad
    ax.plot([x, x + km * 1000], [y, y], color="#333333", lw=2)
    ax.text(x + km * 500, y + 0.25 * pad, f"{km} km", ha="center", fontsize=8, color="#333333")


def north_arrow(ax, side="right"):
    """Add empty space beside the city and put the arrow there, so it never touches the map."""
    x0, x1 = ax.get_xlim()
    pad = 0.12 * (x1 - x0)
    if side == "right":
        ax.set_xlim(x0, x1 + pad)
        x = 1 - 0.5 * pad / (x1 - x0 + pad)
    else:
        ax.set_xlim(x0 - pad, x1)
        x = 0.5 * pad / (x1 - x0 + pad)
    ax.annotate("N", xy=(x, 0.97), xytext=(x, 0.85), xycoords="axes fraction",
                ha="center", va="center", fontsize=9, color="#333333",
                arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.2))


NAMES = {"gba": "GlobalBuildingAtlas", "globfp": "3D-GloBFP", "ghs": "GHS-BUILT-H"}
SHORT = {"gba": "GBA", "globfp": "3D-GloBFP", "ghs": "GHS-BUILT-H"}
SOURCE = ("Data: GlobalBuildingAtlas (CC BY-NC 4.0), 3D-GloBFP, GHS-BUILT-H 2018, GHS-UCDB R2024A city outlines. "
          "Map: Gaukhar Tashibayeva")
outlines = gpd.read_parquet(d / "interim" / "city_boundaries.parquet")


# 1. six cities, one map per pair
def six_city_map(a, b, fname):
    norm = TwoSlopeNorm(vmin=-20, vcenter=0, vmax=20)
    fig, axes = plt.subplots(2, 3, figsize=(13, 9.4), constrained_layout=True)
    for ax, city in zip(axes.ravel(), cfg["cities"]):
        c = gpd.read_parquet(d / "processed" / "grid" / f"{city}.parquet")
        utm = cfg["cities"][city]["utm_epsg"]
        c = c.to_crs(utm)
        ok = comparable(c)
        c[(c["gba_area"] > 0) & ~ok].plot(ax=ax, color=NOT_COMPARABLE, linewidth=0)
        s = c[ok].copy()
        s["diff"] = s[f"{a}_height"] - s[f"{b}_height"]
        s.plot(ax=ax, column="diff", cmap=CMAP, norm=norm, linewidth=0)
        outlines[outlines["city"] == city].to_crs(utm).boundary.plot(ax=ax, color="#555555", lw=0.6)
        ax.set_title(f"{city.capitalize()}   median {s['diff'].median():+.1f} m", fontsize=11)
        ax.set_axis_off()
        scalebar(ax)
        north_arrow(ax)
    sm = plt.cm.ScalarMappable(cmap=CMAP, norm=norm)
    cb = fig.colorbar(sm, ax=axes, shrink=0.5, orientation="horizontal", pad=0.02, extend="both")
    cb.set_label(f"{NAMES[a]} minus {NAMES[b]}, m  (blue: {SHORT[a]} lower, red: {SHORT[a]} higher; "
                 "beige: not comparable)")
    fig.suptitle(f"{SHORT[a]} vs {SHORT[b]}: building height difference in 100 m cells", fontsize=13)
    fig.get_layout_engine().set(rect=(0, 0.03, 1, 0.97))
    fig.text(0.5, 0.008, SOURCE, ha="center", fontsize=7, color="#666666")
    fig.savefig(figs / fname, dpi=200)
    plt.close(fig)


six_city_map("gba", "globfp", "map_grid_gba_minus_globfp.png")
six_city_map("gba", "ghs", "map_grid_gba_minus_ghs.png")
six_city_map("globfp", "ghs", "map_grid_globfp_minus_ghs.png")

# 2. Bishkek against the reference
city = "bishkek"
utm = cfg["cities"][city]["utm_epsg"]
c = gpd.read_parquet(d / "processed" / "grid" / f"{city}.parquet")
ref = gpd.read_parquet(d / "interim" / "reference" / "bishkek_wv2_2019.parquet")
wv2 = gpd.read_file(next((d / "raw" / "watson2022").rglob("wv2_buildings_all.shp")))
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
    north_arrow(ax, "left")
sm = plt.cm.ScalarMappable(cmap=CMAP, norm=norm)
cb = fig.colorbar(sm, ax=axes, shrink=0.5, orientation="horizontal", pad=0.03, extend="both")
cb.set_label("product minus WorldView-2 2019 reference, m  (blue: lower, red: higher)")
fig.suptitle("Bishkek, 100 m cells, three products against the reference", fontsize=13)
fig.get_layout_engine().set(rect=(0, 0.05, 1, 0.95))
fig.text(0.5, 0.012, "Reference: WorldView-2 building heights, Watson et al. (2022), CC BY 4.0. " + SOURCE,
         ha="center", fontsize=7, color="#666666")
fig.savefig(figs / "map_bishkek_vs_reference.png", dpi=200)
print("done")
