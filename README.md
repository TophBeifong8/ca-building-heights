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

I call the difference "product minus reference" a *discrepancy*, not an error, because the reference has its own error too.

## Project parts

1. **Point cloud processing** – Pléiades point cloud → ground and surface models → building heights for Almaty.
2. **Benchmark** – products vs reference in Almaty and Bishkek, products vs each other in all six cities.
3. **What the discrepancy depends on** – breakdown by building height, density and slope, plus a simple XGBoost + SHAP model checked with spatial cross-validation.
4. **3D maps** – building heights and discrepancies.

## Status

Work in progress (December 2026 – January 2027).

## Data

Raw data is not stored here. Some of it can't be shared again (GlobalBuildingAtlas heights are CC BY-NC 4.0), and the files are big. The scripts in `scripts/` download everything from the original sources. See `DATA.md` for the list and licences.

## How to run

```bash
conda env create -f environment.yml
conda activate cabh
pip install -e .
python scripts/download_ghsl.py
python scripts/download_bishkek_reference.py
python scripts/make_city_boundaries.py
python scripts/prepare_bishkek_reference.py
pytest
```

## License

Code: MIT. Data belongs to its authors, see `DATA.md`.
