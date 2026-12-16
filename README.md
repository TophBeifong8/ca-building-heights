# How tall are Central Asian cities?

Gaukhar Tashibayeva

There are now several global maps of building height, but nobody has really checked how well they work in Central Asia. This project checks three of them in six cities: Almaty, Astana, Tashkent, Bishkek, Dushanbe and Ashgabat.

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
- Both are much sharper than what the global products are made from (0.5–0.7 m stereo images), come from a different source, and are published with their methods (CC BY 4.0).
- Both have field checks: about 1.7 m mean error on 11 buildings in Bishkek (Watson et al., 2022), and 15 buildings in Almaty measured by Amey et al. (2021), which I use to check my own Pléiades heights.
- The dates are close to the products (2017 and 2019 vs 2018–2020). Older scenes (Pléiades 2013 for Bishkek, 2014 for Almaty) are left out.
- OpenStreetMap heights are not used as a reference: few buildings have them, and GlobalBuildingAtlas itself uses OSM outlines, so it is not independent.
- Known limits: the Almaty point cloud does not see small one-storey houses, so Almaty is used for mid- and high-rise buildings, and Bishkek for low-rise.

I call the difference "product minus reference" a *discrepancy*, not an error, because the reference has its own error too.

## Project parts

1. **Point cloud processing** – Pléiades point cloud → ground and surface models → building heights for Almaty.
2. **Benchmark** – products vs reference in Almaty and Bishkek, products vs each other in all six cities.
3. **What the discrepancy depends on** – breakdown by building height, density and slope, plus a simple XGBoost + SHAP model checked with spatial cross-validation.
4. **3D maps** – building heights and discrepancies.

## Results so far

All numbers are "product minus reference" (or product minus product) in metres.
Negative means the product is lower. Tables are in `results/`, figures in `results/figures/`.

### 1. Is my Almaty reference good enough?

I compared the Pléiades heights with 15 buildings measured in the field by Amey et al. (2021).
The median difference is +0.9 m and the mean absolute difference is 3.7 m. The two tallest
towers (about 100 m in the field) come out at about 100 and 93 m. So the point cloud works for
mid- and high-rise buildings. Small one-storey houses are a different story: about 30% of
footprints in the pilot areas show almost no height in the point cloud, so they are flagged
and left out in Almaty.

![Field check](results/figures/almaty_field_check.png)

### 2. Single buildings: Bishkek and Almaty

About 41% of the 27,973 reference buildings in Bishkek could be matched one-to-one with each
product (footprint overlap IoU ≥ 0.5, after a ~3 m shift between the outlines was removed).

| Height class | GBA, Bishkek | GBA, Almaty | 3D-GloBFP, Bishkek | 3D-GloBFP, Almaty |
|---|---|---|---|---|
| < 6 m | −0.7 | (flagged) | +6.8 | (flagged) |
| 6–15 m | −3.3 | −0.9 | +5.3 | +9.3 |
| 15–30 m | −7.7 | −6.9 | +5.5 | +12.8 |
| > 30 m | −17.9 | −20.1 | too few | +7.7 |

Mean difference by reference height class, m.

The pattern is the same in both cities, even though the references are very different:

- **GlobalBuildingAtlas is too low, and more so for taller buildings.** Low houses are close
  to right; buildings over 30 m are about 18–20 m too low.
- **3D-GloBFP is too high almost everywhere,** by about 5–7 m in Bishkek, and by 9–13 m for
  mid-rise buildings in Almaty. Even one-storey houses get about +6 m.

![Bishkek, single buildings](results/figures/bishkek_bland_altman.png)
![Almaty, single buildings](results/figures/almaty_bland_altman.png)

### 3. Six cities on a 100 m grid

Here there is no reference in four of the six cities, so I compare the products with each
other. Heights are compared only in cells where both building-level products see about the
same amount of building (24–46% of cells, depending on the city).

- The order is the same in every city: **GBA < GHS-BUILT-H < 3D-GloBFP.**
- GBA is 6.5–9.4 m lower than 3D-GloBFP (median per cell), and 1.5–4 m lower than GHS-BUILT-H.
- In Bishkek, where the reference can also be put on the grid, GHS-BUILT-H is +2.0 m,
  GBA −2.0 m and 3D-GloBFP +6.3 m (medians). So on the grid GHS-BUILT-H and GBA are
  about equally close, from opposite sides.
- In Dushanbe and Ashgabat, 3D-GloBFP hardly follows the pattern of tall and low areas seen
  by the other two products (rank correlation with GHS-BUILT-H close to 0).

![Six cities, GBA vs 3D-GloBFP](results/figures/map_grid_gba_minus_globfp.png)
![Bishkek grid vs reference](results/figures/map_bishkek_vs_reference.png)

Maps for the other two pairs: `map_grid_gba_minus_ghs.png`, `map_grid_globfp_minus_ghs.png`.

### 4. What does the difference depend on?

I gave an XGBoost model only things about the building and its surroundings (footprint
size and shape, how dense the area is, slope), never the heights themselves or the city
name, and tested it on 1 km blocks it had not seen. SHAP then shows which of these inputs
matter most.

- **Footprint size is the main factor.** In Almaty, big apartment blocks get the largest
  differences: GBA a few metres too low, 3D-GloBFP up to about 15 m too high.
- The model explains half of the 3D-GloBFP difference in Almaty (R² 0.50), but only about a
  fifth for GBA (0.19–0.21). In Bishkek the 3D-GloBFP difference is mostly a constant +6 m
  offset, so there is nothing left to explain (R² 0.00).
- This shows what the differences go together with, not what causes them.

![SHAP](results/figures/geoai_shap_importance.png)

### Limits

- The two references are from different years (2017, 2019) and made in different ways, so
  the cities are not compared with each other as a ranking.
- Almaty covers three 2×2 km pilot areas, not the whole city.
- Small houses in Almaty can't be checked with the point cloud.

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
in `config.yaml`. Random parts (bootstrap, XGBoost) use a fixed seed, so the numbers
come out the same each time.

## License

Code: MIT. Data belongs to its authors, see `DATA.md`.
