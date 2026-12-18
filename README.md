# How tall are Central Asian cities?

Gaukhar Tashibayeva

There are now several global maps of building height. Their authors test them mostly in other parts of the world, and I found no study that checks them against independent building heights in Central Asia. This project does that for three of them in six cities: Almaty, Astana, Tashkent, Bishkek, Dushanbe and Ashgabat.

The three products:

- **GlobalBuildingAtlas** (TUM, 2025): heights for single buildings, mostly 2019.
- **3D-GloBFP** (2024): heights for single buildings, 2020.
- **GHS-BUILT-H** (JRC): average height on a 100 m grid, 2018.

## What I compare them with

- **Almaty**: my own building heights from a Pléiades satellite point cloud (2017), processed with PDAL.
- **Bishkek**: published building heights from WorldView-2 (2019) by Watson et al. (2022).
- **The other four cities**: there is no independent reference, so I only look at how much the three products agree with each other.

Why these two references:

- I found no open airborne lidar or official 3D city model for any of the six cities. These are the only open, building-level height data for the region I could find.
- Both are much sharper than what the global products are made from (0.5–0.7 m stereo images), come from a different source, and are published together with a paper that explains how they were made.
- Both have field checks: a mean absolute error of 1.8 m on 11 buildings in Bishkek (Watson et al., 2022), and 15 buildings in Almaty measured by Amey et al. (2021), which I use to check my own Pléiades heights. Both field sets are small, and the Bishkek one has only buildings of 16–57 m.
- The dates are close to the products (2017 and 2019 vs 2018–2020). Older scenes (Pléiades 2013 for Bishkek, 2014 for Almaty) are left out.
- OpenStreetMap heights are not used as a reference: few buildings have them, and GlobalBuildingAtlas itself uses OSM outlines, so it is not independent.
- Known limits: the Almaty point cloud does not see small one-storey houses, so Almaty is used for mid- and high-rise buildings, and Bishkek for low-rise. The Bishkek heights for low houses were not checked in the field, so that part rests on the reference alone.

I call the difference "product minus reference" a *discrepancy*, not an error, because the reference has its own error too.

## Project parts

1. **Point cloud processing** – Pléiades point cloud → ground and surface models → building heights for Almaty.
2. **Benchmark** – products vs reference in Almaty and Bishkek, products vs each other in all six cities.
3. **What the discrepancy depends on** – breakdown by building height, density and slope, plus a simple XGBoost + SHAP model checked with spatial cross-validation.
4. **3D maps** – building heights and discrepancies.

## Results so far

All numbers are "product minus reference" (or product minus product) in metres.
Negative means the product is lower. Tables are in `results/`, figures in `results/figures/`.

### 1. How good is my Almaty reference?

**Ground filter.** Building height = surface minus ground, so the ground has to be right.
I used the cloth simulation filter (CSF). SMRF with PDAL's default settings took many flat
roofs as ground: 55% of large buildings (outline ≥ 300 m²) got a height under 2 m, against
11% with CSF (`results/almaty_ground_filters.csv`). Neither filter was tuned in a systematic
way, and I chose CSF after looking at the field buildings, so the field check below is not
fully independent of that choice.

**Field check.** Amey et al. (2021) measured 15 buildings with a laser range finder. Their
height is the vertical distance plus 1.8 m instrument height. I place the measured corners
on the map and take the point cloud height inside the outline they fall on.

| Point cloud minus field, m | all 15 | 7 reliable |
|---|---|---|
| median nDSM (used below) vs field height | median −2.9, MAE 6.6 | median −2.9, MAE 5.3 |
| median nDSM vs ground-adjusted field height | median −2.9, MAE 5.0 | median −2.2, MAE 4.1 |
| 90th percentile vs field height | median −1.6, MAE 5.6 | median −1.6, MAE 4.7 |

The ground-adjusted height allows for the slope between the observer and the building,
but its ground comes from the same point cloud. A building counts as reliable if its
corners clearly fall on one outline that no other field building uses. This rule uses
geometry only, but I wrote it after a first look at the data.

- The heights I use are about 3 m lower than the field heights, with a wide spread.
  Amey et al. (2021) also found Pléiades heights too low for most of these buildings.
  So in Almaty the products' real difference is probably about 3 m more negative than in
  the tables below: GlobalBuildingAtlas a bit lower still, 3D-GloBFP a bit less high.
- The two towers (about 100 m in the field) come out at 98 and 92 m.
- Some buildings are far off even with a clear outline, for example building 4 (4 m
  against 18 m). With 15 buildings this is a rough check, not a full validation.

![Field check](results/figures/almaty_field_check.png)
![Field buildings](results/figures/almaty_field_buildings_map.png)

**Small houses.** 29% of footprints in the pilot areas get a height under 2 m. This is
45% of outlines under 100 m² but 9% of outlines over 500 m² (`results/almaty_low_flag.csv`).
Moving all outlines by up to 4 m lowers it only to 28%, so it is not an outline shift.
Small roofs that the point cloud does not resolve are the most likely reason, but new
buildings, wrong outlines and roofs taken as ground can be in there too. These footprints
are flagged and left out in Almaty.

### 2. Single buildings: Bishkek and Almaty

About 41% of the 27,973 reference buildings in Bishkek could be matched one-to-one with each
product (footprint overlap IoU ≥ 0.5, after a ~3 m shift between the outlines was removed).
Only matched buildings are compared, and these tend to be simpler, stand-alone buildings.

| Height class | GBA, Bishkek | GBA, Almaty | 3D-GloBFP, Bishkek | 3D-GloBFP, Almaty |
|---|---|---|---|---|
| < 6 m | −0.7 | (flagged) | +6.8 | (flagged) |
| 6–15 m | −3.3 | −0.9 | +5.3 | +9.3 |
| 15–30 m | −7.7 | −6.9 | +5.5 | +12.8 |
| > 30 m | −17.9 | −20.1 | −8.3 (only 17) | +7.7 |

Mean difference by reference height class, m. The Almaty reference is itself about 3 m
low (part 1).

The pattern is the same in both cities, even though the references are very different:

- **GlobalBuildingAtlas is lower than the reference, and more so for taller buildings.**
  Low houses are close; buildings over 30 m are about 18–20 m lower.
- **3D-GloBFP is higher than the reference almost everywhere,** by about 5–7 m in Bishkek,
  and by 9–13 m for mid-rise buildings in Almaty. Even one-storey houses get about +6 m.
  The 17 tall buildings in Bishkek are the exception, too few to say much.

I checked whether the Bishkek numbers change with the choices behind them
(`scripts/bishkek_sensitivity.py`, `results/bishkek_sensitivity.csv`):

- Softer matching (IoU ≥ 0.3, 16.7–16.9 thousand buildings instead of 11.5–11.7 thousand)
  and keeping only reference buildings with high detection confidence (top half) change
  the mean differences by less than 0.7 m in every class with 90 or more buildings.
- If the height classes are set by the mean of both heights instead of the reference
  height, the GlobalBuildingAtlas pattern stays (from −1.2 m for low to −11 m at 15–30 m).
  For 3D-GloBFP the overall +6 m stays, but its change with height flips: from +3 m for low
  to +9 m at 15–30 m. So for 3D-GloBFP I only trust the overall offset, not how it changes
  with height.

![Bishkek, single buildings](results/figures/bishkek_bland_altman.png)
![Almaty, single buildings](results/figures/almaty_bland_altman.png)

### 3. Six cities on a 100 m grid

Here there is no reference in four of the six cities, so I compare the products with each
other. Heights are compared only in cells where both building-level products see about the
same amount of building (24–46% of cells, depending on the city). For the two building
products the cell height is the footprint-area-weighted mean. GHS-BUILT-H divides building
volume by its own built-up surface, so the three are close but not exactly the same quantity.
Agreement between products is not the same as accuracy.

- The order is the same in every city: **GBA < GHS-BUILT-H < 3D-GloBFP.**
- GBA is 6.5–9.4 m lower than 3D-GloBFP (median per cell), and 1.5–4 m lower than GHS-BUILT-H.
- In Bishkek, where the reference can also be put on the grid, GHS-BUILT-H is +2.0 m,
  GBA −2.0 m and 3D-GloBFP +6.3 m (medians). GHS-BUILT-H and GBA have similar median
  differences from opposite sides; the mean absolute difference is 3.2 m and 2.9 m.
- In Dushanbe and Ashgabat, 3D-GloBFP hardly follows the pattern of tall and low areas seen
  by the other two products (rank correlation with GHS-BUILT-H close to 0).

![Six cities, GBA vs 3D-GloBFP](results/figures/map_grid_gba_minus_globfp.png)
![Bishkek grid vs reference](results/figures/map_bishkek_vs_reference.png)

Maps for the other two pairs: `map_grid_gba_minus_ghs.png`, `map_grid_globfp_minus_ghs.png`.

### 4. What goes together with the difference? (exploratory)

First a simple breakdown: in Almaty, among the quarter of buildings with the largest
footprints, 3D-GloBFP is on average 15 m higher than the reference and GlobalBuildingAtlas
2.8 m lower (`results/geoai_strata.csv`).

Then an XGBoost model per city and product. It gets only things about the building and
its surroundings (footprint size and shape, neighbours, built-up share within 100 m,
slope), never a height or the city name, and is tested on 1 km blocks it has not seen.
SHAP values are taken on those held-out blocks.

- The model explains about half of the 3D-GloBFP difference in Almaty (R² 0.49) and about a
  fifth of the GlobalBuildingAtlas difference (0.19–0.20). For 3D-GloBFP in Bishkek it does
  no better than the mean (R² 0.00), so that model is not interpreted.
- In the three models that work, footprint area matters most. Large footprints are usually
  tall buildings, so this mostly repeats the height result in part 2.
- Almaty has only 16 blocks in three small areas, so its numbers are rough.
- This shows what the differences go together with, not what causes them.

![SHAP](results/figures/geoai_shap_importance.png)

### Limits

- The two references are from different years (2017, 2019) and made in different ways, so
  the cities are not compared with each other as a ranking.
- I did not remove buildings that were built or torn down between the reference date and
  the product dates (2017 vs 2019–2020 in Almaty). New buildings can add to the differences.
- Almaty covers three 2×2 km pilot areas (12 km²), not the whole city.
- The Almaty reference is about 3 m lower than the field heights (part 1), small houses
  can't be checked with it, and the ground filter was chosen with the same field buildings.
- In Bishkek the low-rise heights were not checked in the field (the field buildings are
  16–57 m), and the reference outlines come from a neural network, not from a survey.
- Only about 41% of the Bishkek reference buildings could be matched, so harder cases
  (joined or complex buildings) are mostly left out.
- Height classes are set by the reference height. When the reference has its own error,
  this can bend the trend with height. In Bishkek the GlobalBuildingAtlas trend holds with
  other classes, the 3D-GloBFP trend does not (see part 2).
- Few buildings are over 30 m: 79–126 per product in Almaty, 102 for GlobalBuildingAtlas in Bishkek, and only 17 for
  3D-GloBFP in Bishkek.

## Status

Work in progress (December 2026 – January 2027).

## Data

Raw data is not stored here. Some of it can't be shared again (GlobalBuildingAtlas heights are CC BY-NC 4.0), and the files are big. The scripts in `scripts/` download everything from the original sources. See `DATA.md` for the list and licences.

## How to run

```bash
conda env create -f environment.yml
conda activate cabh
pip install -e .
./run_all.sh
```

`run_all.sh` lists every step in order, from downloading the data to the final tables
in `results/`. It downloads about 20 GB. All settings (cities, tiles, thresholds) are
in `config.yaml`. Random parts (bootstrap, XGBoost) use a fixed seed. The Bishkek and
Almaty parts were re-run from a fresh download in December 2026 and gave the same tables.

## License

Code: MIT. Data belongs to its authors, see `DATA.md`.
