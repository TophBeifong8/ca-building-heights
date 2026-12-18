#!/usr/bin/env bash
# Run the whole project from scratch, in order. Needs the cabh conda environment.
# Downloads about 20 GB; the point cloud steps take about 2 hours.
set -euo pipefail
cd "$(dirname "$0")"

# 1. data
python scripts/download_ghsl.py
python scripts/download_bishkek_reference.py
python scripts/download_products.py
python scripts/download_rasters.py

# 2. cut everything to the six cities
python scripts/make_city_boundaries.py
python scripts/clip_globfp.py
python scripts/clip_gba.py
python scripts/prepare_bishkek_reference.py
python scripts/product_low_heights.py

# 3. Bishkek: building by building against WorldView-2
python scripts/bishkek_benchmark.py
python scripts/bishkek_sensitivity.py
python scripts/plot_bishkek_bland_altman.py

# 4. Almaty: point cloud -> heights, field check, comparison
python scripts/almaty_pilot_ndsm.py
python scripts/almaty_pilot_ndsm.py --ground smrf
python scripts/almaty_field_check.py
python scripts/plot_almaty_field_check.py
python scripts/almaty_ground_filters.py
python scripts/almaty_benchmark.py
python scripts/almaty_low_flag.py
python scripts/almaty_buffer_check.py
python scripts/almaty_outline_merge.py
python scripts/plot_almaty_bland_altman.py

# 5. 100 m grid, six cities
python scripts/make_grid.py
python scripts/grid_agreement.py
python scripts/plot_grid_agreement.py
python scripts/plot_grid_maps.py

# 6. what the discrepancy goes together with
python scripts/build_features.py
python scripts/geoai.py
python scripts/export_arcgis.py     # layers for ArcGIS Online

pytest -q
