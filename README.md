# How tall are Central Asian cities?

Gaukhar Tashibayeva

There are now several global maps of building height. Their authors test them mostly in other parts of the world, and as of December 2026 I did not find a published check of these products against independent building heights in Central Asian cities. So I took three of them and compared them in six cities: Almaty, Astana, Tashkent, Bishkek, Dushanbe and Ashgabat. Only two of them, Almaty and Bishkek, have independent building heights to check against.

The three products:

- GlobalBuildingAtlas (TUM, 2025): heights for single buildings, mostly 2019.
- 3D-GloBFP (2024): heights for single buildings, 2020.
- GHS-BUILT-H (JRC): average height on a 100 m grid, 2018.

## What I compare them with

- Almaty: my own building heights from a Pléiades satellite point cloud (2017), processed with PDAL.
- Bishkek: published building heights from WorldView-2 (2019) by Watson et al. (2022).
- Astana, Tashkent, Dushanbe, Ashgabat: I have no reference there, so I only compare the products with each other.

Why these two references? I could not find open airborne lidar or an official 3D city model for any of the six cities. These two are the only open building-level heights for the region that I found. Both come from 0.5–0.7 m stereo images, which is much sharper than what the global products use, and both have a paper that explains how they were made.

Both were also checked in the field, but only on a few buildings. Watson et al. (2022) got a mean absolute error of 1.8 m on 11 buildings in Bishkek, all between 16 and 57 m tall. In Almaty, Amey et al. (2021) measured 15 buildings, and I use them to check my own heights.

The dates are close to the products (2017 and 2019 against 2018–2020). There are older Pléiades scenes (2013 for Bishkek, 2014 for Almaty), but I left them out.

I don't use OpenStreetMap heights. Few buildings have them, and GlobalBuildingAtlas uses OSM outlines itself.

The Almaty point cloud often gives no usable height for small footprints (part 1), so in Almaty I look mostly at mid- and high-rise buildings, and in Bishkek also at low houses.

I call "product minus reference" a discrepancy and not an error, because the reference is not perfect either.

## Project parts

1. Point cloud processing: Pléiades point cloud → ground and surface models → building heights for Almaty.
2. Benchmark: products against the reference in Almaty and Bishkek, products against each other in all six cities.
3. What the discrepancy depends on: breakdown by building height, density and slope, plus an XGBoost + SHAP model with spatial cross-validation.
4. 3D maps of building heights and discrepancies (ArcGIS).

## Results so far

All numbers are product minus reference (or product minus product) in metres. Negative means the product is lower. Tables are in `results/`, figures in `results/figures/`.

### 1. How good is my Almaty reference?

#### Ground filter

Building height is surface minus ground, so the ground has to be right. I used the cloth simulation filter (CSF). I also tried SMRF with PDAL's default settings: 55% of large buildings (outline ≥ 300 m²) ended up under 2 m, against 11% with CSF (`results/almaty_ground_filters.csv`). Most likely SMRF took many flat roofs for ground, though a wrong outline or a building that wasn't there yet in 2017 can also give a large outline with no height. I didn't tune either filter properly, and I picked CSF after looking at the field buildings, so the field check below is not fully independent.

#### Field check

Amey et al. (2021) measured 15 buildings with a laser range finder. I take the field height of each building as given in their Figure S7. Their Table S5 also lists every shot: where the observer stood, the distance and compass direction to the corner, and the vertical distance to the roof. From these I rebuild the corners, assign each corner to the nearest GlobalBuildingAtlas outline, and take the point cloud height inside that outline. So the field check also goes through GlobalBuildingAtlas outlines.

The compass directions are probably magnetic. The magnetic declination in Almaty is about 5° east, so I turn them by 5°. An earlier version of the script tried 0° and 5° and kept the one that put the corners closer to the outlines, which was also 5°. With 0° the corners are 2.4 m from the nearest outline instead of 1.1 m (median), several buildings get the wrong outline, and all 15 give a median of −4.6 m and an MAE of 11.3 m. Only 5 buildings then have a clear outline match (median −2.9 m, MAE 3.7 m). Details: `results/almaty_field_check_declination.csv`.

| Point cloud minus field, m | all 15 | 7 with a clear outline match |
|---|---|---|
| median nDSM (used below) vs field height | median −2.9, MAE 6.6 | median −2.9, MAE 5.3 |
| median nDSM vs ground-adjusted field height | median −3.2, MAE 4.6 | median −3.2, MAE 4.1 |
| 90th percentile vs field height | median −1.6, MAE 5.6 | median −1.6, MAE 4.7 |

The ground-adjusted height takes the slope between the observer and the building into account. It starts from the single shots, so it needs the height of the device above the ground, which the authors don't give. The Figure S7 heights are the vertical distance plus about 1.8 m (1.5–2.3 m per building), so I use 1.8 m. The roof check below uses it too, but the main field heights don't depend on it. Both ground values (at the observer and at the corner) come from the point cloud, so it is not independent of it.

A building has a clear outline match when at least 75% of its corners go to the same nearest outline, their median distance to it is at most 3 m, and no other field building uses that outline. This is geometry only. It says that the field building and the outline can be linked, not that the height is right, and I wrote the rule after a first look at the data.

As an extra check I also flag buildings where the point cloud roof next to the corners (measured from the point cloud ground at the observer) is more than 5 m off the measured roof. The flag is raised for 5 buildings (7, 11, 12, 13 and 15), but only building 15 is among the 7 with a clear outline match: it is a low podium around two towers, and its measured corners are a few metres from one of them. Because this flag uses the point cloud itself, I keep it out of the main table. Without building 15 the 6 remaining buildings give a median of −3.8 m and an MAE of 5.5 m, and the 90th percentile looks better (MAE 2.9 m), partly just because the worst roof was taken out.

The median difference is about −3 m, but single buildings are much further off: the MAE is 6.6 m for all 15 and 5.3 m for the 7 with a clear match. Building 4, for example, gets 4 m against 18 m. Amey et al. (2021) also found Pléiades heights too low for most of these buildings. If the −3 m holds for all buildings, the Almaty differences in the tables below are about 3 m more negative: GlobalBuildingAtlas a bit lower still, 3D-GloBFP a bit less high. With 15 buildings I can't show that it holds.

The two towers come out at 98 and 92 m against about 101 and 102 m in the field. Their outline match is ambiguous, so they are an example, not proof.

![Field check](results/figures/almaty_field_check.png)
![Field buildings](results/figures/almaty_field_buildings_map.png)

The two products on the same 15 buildings: `results/figures/almaty_field_check_products.png`.

#### Small houses

29% of the GlobalBuildingAtlas footprints in the pilot areas get a height under 2 m: 45% of outlines under 100 m², but only 9% of outlines over 500 m² (`results/almaty_low_flag.csv`).

I checked two things that could cause this. Moving all outlines by up to 4 m only brings it down to 28%, so it is not a simple shift (`results/almaty_outline_shift.csv`). The 2 m inner buffer is not the cause either: without a buffer, 50% of the small outlines get under 2 m, more than with it (`results/almaty_buffer_check.csv`).

So the point cloud often gives no usable height for small footprints. Missing small roofs is a plausible reason, not a proven one, and it does not apply to most small outlines (55% of them get more than 2 m), and I can't say it for each building. Wrong outlines, houses built after 2017 and roofs taken as ground can be in there too. These footprints are flagged and left out in Almaty.

### 2. Single buildings: Bishkek and Almaty

In Bishkek about 41% of the 27,973 reference buildings could be matched one-to-one with each product (footprint overlap IoU ≥ 0.5, after removing a ~3 m shift between the outlines). Only matched buildings are compared, and these are mostly simpler, stand-alone buildings.

In Almaty there are no reference outlines, so the point cloud height is read inside each product's own outline. This makes the Almaty comparison not fully independent of the products' geometry.

| Height class | GBA, Bishkek | GBA, Almaty | 3D-GloBFP, Bishkek | 3D-GloBFP, Almaty |
|---|---|---|---|---|
| < 6 m | −0.7 | (flagged) | +6.8 | (flagged) |
| 6–15 m | −3.3 | −0.9 | +5.3 | +9.3 |
| 15–30 m | −7.7 | −6.9 | +5.5 | +12.8 |
| > 30 m | −17.9 | −20.1 | −8.3 (only 17) | +7.7 |

Mean difference by reference height class, m. The Almaty reference is itself about 3 m low (part 1).

The two cities show the same pattern, even though the references are made in very different ways.

GlobalBuildingAtlas is lower than the reference, and the taller the building, the bigger the gap. Low houses are close, buildings over 30 m are about 18–20 m lower.

3D-GloBFP is higher than the reference almost everywhere: by about 5–7 m in Bishkek, and by 9–13 m for buildings of 6–30 m in Almaty. Even one-storey houses in Bishkek get about +6 m. The 17 tall buildings in Bishkek go the other way, but that is too few to say anything.

In Almaty, 3D-GloBFP sometimes joins several buildings into one outline, and then the point cloud median inside it takes in yards and lower roofs. Of the 4,383 3D-GloBFP outlines with a usable, not-low reference height, 188 (4.3%) hold the inner points of two or more GlobalBuildingAtlas buildings (`results/almaty_outline_merge.csv`). Without them the Almaty means go down by about 1 m: +8.5 m at 6–15 m, +11.7 m at 15–30 m, +5.4 m over 30 m (`results/almaty_outline_merge_by_class.csv`). So in this comparison these merges account for only part of the gap. This is not a test of cause, just a split of the data. Other outline differences, yards inside outlines, shifted edges and new buildings can still be in the rest.

GlobalBuildingAtlas gives many buildings almost no height: under 2 m for 6–28% of buildings, depending on the city (28% in Dushanbe, 19% in Astana, 15% in Bishkek; `results/product_low_heights.csv`). For 3D-GloBFP it is 0.3–1.7%. This comes from the product and adds to the lower GlobalBuildingAtlas averages. On the grid the effect is smaller, because these are mostly small buildings (up to 15% of the footprint area) and the cell height is weighted by area.

The two references agree on the order of the products, but they are not fully independent of the products: in Almaty I read the height inside the products' own outlines.

I also checked how much the Bishkek numbers depend on my choices (`scripts/bishkek_sensitivity.py`, `results/bishkek_sensitivity.csv`). With softer matching (IoU ≥ 0.3, 16.7–16.9 thousand buildings instead of 11.5–11.7 thousand), or with only the reference buildings with high detection confidence, the mean differences move by less than 0.7 m for GlobalBuildingAtlas in every class and for 3D-GloBFP up to 30 m. 3D-GloBFP over 30 m is not stable: with softer matching it goes from −8.3 to −1.3 m (53 buildings).

Height classes set by the reference height can bend the trend, because the reference has its own error. So I also set the classes by the mean of both heights. For GlobalBuildingAtlas the pattern stays (from −1.2 m for low buildings to −11 m at 15–30 m). For 3D-GloBFP the overall +6 m stays, but the trend flips: from +3 m for low buildings to +9 m at 15–30 m. So for 3D-GloBFP I trust the overall offset, not how it changes with height.

![Bishkek, single buildings](results/figures/bishkek_bland_altman.png)
![Almaty, single buildings](results/figures/almaty_bland_altman.png)

### 3. Six cities on a 100 m grid

In four of the six cities there is no reference, so here I compare the products with each other. Agreement between products doesn't mean they are right.

I use only cells where both building-level products see about the same amount of building (24–46% of cells, depending on the city). For the two building products the cell height is the footprint-area-weighted mean. GHS-BUILT-H divides building volume by its own built-up surface, so it's close to that but not exactly the same thing.

- By median, the order is the same in every city: GBA < GHS-BUILT-H < 3D-GloBFP. By mean it holds too, except that in Astana and Ashgabat GBA and GHS-BUILT-H are about equal (+0.5 and −0.1 m).
- GBA is 6.5–9.4 m lower than 3D-GloBFP (median per cell), and 1.5–4 m lower than GHS-BUILT-H.
- In Bishkek I can put the reference on the grid too. There GHS-BUILT-H is +2.0 m, GBA −2.0 m and 3D-GloBFP +6.3 m (medians), with a mean absolute difference of 3.2, 2.9 and 7.1 m. Here I only require enough reference buildings in a cell, not that the products cover the same area, so missing or extra buildings in a product are mixed into the height difference.
- In Dushanbe and Ashgabat, 3D-GloBFP hardly follows the tall and low areas that the other two products show (rank correlation with GHS-BUILT-H close to 0).
- In the four cities without a reference this only shows that the products disagree in the same way. It doesn't show which one is closer to the real heights there.

![Six cities, GBA vs 3D-GloBFP](results/figures/map_grid_gba_minus_globfp.png)
![Bishkek grid vs reference](results/figures/map_bishkek_vs_reference.png)

Maps for the other two pairs: `map_grid_gba_minus_ghs.png`, `map_grid_globfp_minus_ghs.png`. Medians of all three products per city: `grid_medians_by_city.png`.

### 4. What goes together with the difference?

This part is exploratory. First a simple breakdown: in Almaty, for the quarter of buildings with the largest footprints, 3D-GloBFP is on average 15 m higher than the reference and GlobalBuildingAtlas 2.8 m lower (`results/geoai_strata.csv`).

Then I trained an XGBoost model per city and product. It only gets things about the building and what's around it (footprint size and shape, neighbours, built-up share within 100 m, slope), never a height or the city name. I test it on 1 km blocks it hasn't seen and take the SHAP values on those blocks.

I score the model against a baseline that predicts the mean of the training blocks (1 − error of the model / error of the baseline). The model explains about half of the 3D-GloBFP difference in Almaty (0.49; the usual R² is 0.43) and about a fifth of the GlobalBuildingAtlas difference (0.19–0.20; usual R² 0.18–0.19). For 3D-GloBFP in Bishkek it does no better than the mean (0.00), so I don't interpret that one. Its SHAP values are still in the table, marked with `model_beats_baseline = False`.

In the three models that work, footprint area matters most. Large footprints are usually tall buildings, so this mostly repeats what part 2 already shows. Almaty has only 16 blocks in three small areas, so its numbers are rough.

![SHAP](results/figures/geoai_shap_importance.png)

### Limits

- The two references are from different years (2017, 2019) and made in different ways, so I don't rank the cities against each other.
- I did not remove buildings that were built or torn down between the reference date and the product dates (2017 vs 2019–2020 in Almaty). New buildings can add to the differences.
- Almaty covers three 2×2 km pilot areas (12 km²), not the whole city.
- The Almaty reference is about 3 m lower than the field heights (with a much wider spread for single buildings) and often gives no usable height for small footprints.
- Some choices in the Almaty field check were made after looking at the data: the ground filter, the outline matching rule and, in an earlier version, the compass declination.
- In Bishkek the low-rise heights were never checked in the field (the field buildings are 16–57 m), and the reference outlines come from a neural network.
- Only about 41% of the Bishkek reference buildings could be matched, so joined and complex buildings are mostly left out.
- There are few buildings over 30 m: 79–126 per product in Almaty, 102 for GlobalBuildingAtlas in Bishkek, and only 17 for 3D-GloBFP in Bishkek.
- The GeoAI part shows what the differences go together with, not what causes them.

## Data

Raw data is not stored here. The files are big and come under different licences. The scripts in `scripts/` download everything from the original sources. See `DATA.md` for the list and licences.

## How to run

```bash
conda env create -f environment.yml
conda activate cabh
pip install -e .
./run_all.sh
```

`run_all.sh` runs every step in order, from downloading the data to the final tables in `results/`. It downloads about 20 GB. All settings (cities, tiles, thresholds) are in `config.yaml`. Random parts (bootstrap, XGBoost) use a fixed seed. On 18 December 2026 I re-ran the Bishkek and Almaty parts from a fresh download and got the same tables (`results/rerun_log.md`).

## License

Code: MIT. Data belongs to its authors, see `DATA.md`.
