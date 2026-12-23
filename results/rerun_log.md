# Re-run from a fresh download, 18 December 2026

Everything was downloaded again from the original sources (Zenodo, Hugging Face,
figshare, JRC, OpenTopography, Copernicus DEM) into an empty `data/` folder and
the scripts were run as in `run_all.sh`.

## Bishkek

`bishkek_benchmark.py`, `bishkek_sensitivity.py`, `make_grid.py bishkek`, `grid_agreement.py`

- 27,973 reference buildings in the covered area (67.3 km²)
- `bishkek_discrepancy.csv`, `bishkek_matching.csv`: identical to the earlier files
- `bishkek_sensitivity.csv`: identical (only the label of the main check was renamed)
- Bishkek rows of `grid_agreement.csv` and `grid_cells_by_city.csv`: identical

## Almaty

`almaty_pilot_ndsm.py` (CSF and SMRF) and everything after it, up to `geoai.py`

- point cloud heights of the 15 field buildings: identical to the earlier run (largest difference 0.0 m)
- `almaty_pilot_discrepancy.csv`, `almaty_low_flag.csv`, `geoai_strata.csv`: identical
- changed on purpose in this run: the field check (outline match by geometry only, roof check as a separate flag,
  ground-adjusted height from the point cloud ground only), the low shares that now leave
  out footprints without a height, and the GeoAI score columns

## All six cities

- `product_low_heights.csv`: no building without a height in either product in any city,
  so the grid fix in `src/cabh/grid.py` does not change the grid tables

## Field check, 20 December 2026

`almaty_field_check.py` with a fixed compass declination of 5° instead of choosing 0° or 5° by
the data. The earlier run had also used 5°, so `almaty_field_check.csv` and
`almaty_field_check_summary.csv` are identical. New: `almaty_field_check_declination.csv` (5° and 0°).

## Field check, 23 December 2026

Building 4, SE corner repeat: 84.0 m instead of 74 m. Same outlines as before. Only the ground-adjusted
height of building 4 changed (16.0 to 12.6 m), and so did the ground-adjusted rows in `almaty_field_check_summary.csv`.
