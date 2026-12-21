# Data sources

| Data | What I use it for | Where | Licence |
|---|---|---|---|
| GlobalBuildingAtlas (Zhu et al., 2025) | product to check | Hugging Face `zhu-xlab/GBA.LoD1`, mediaTUM 10.14459/2025mp1782307 | heights, LoD1 and outlines from Google, CLSM or the authors: CC BY-NC 4.0 |
| GlobalBuildingAtlas outlines from OpenStreetMap and Microsoft | product outlines | Hugging Face `zhu-xlab/GBA.ODbLPolygon` | ODbL 1.0 (© OpenStreetMap contributors) |
| 3D-GloBFP (Che et al., 2024), version 4 | product to check | figshare tiles (same files as Zenodo record 15487006; all versions: 10.5281/zenodo.11397014) | CC BY 4.0 |
| GHS-BUILT-H ANBH 2018, R2023A (JRC) | product to check, common 100 m grid | jeodpp.jrc.ec.europa.eu | CC BY 4.0 |
| GHS Urban Centre Database R2024A, V1.2 (JRC) | city boundaries | jeodpp.jrc.ec.europa.eu | CC BY 4.0 |
| Pléiades point cloud, Almaty 2017 (Amey, Watson, Elliott & Walker, 2021) | reference for Almaty | OpenTopography 10.5069/G9H41PMP | CC BY 4.0 on OpenTopography, with a note that commercial use is not permitted; cite Amey et al. (2021) |
| Bishkek building heights (Watson et al., 2022) | reference for Bishkek | Zenodo 10.5281/zenodo.6619130 | CC BY 4.0 |
| Copernicus DEM GLO-30 (ESA) | terrain slope for the GeoAI part | AWS open data `copernicus-dem-30m`, 10.5270/ESA-c5d3d65 | free with attribution: © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA |

## Things to keep in mind

- GlobalBuildingAtlas files are in EPSG:3857. Some files are labelled EPSG:4326 by mistake (see their README).
- GHS-BUILT-H uses the Mollweide projection (ESRI:54009). Its tiles are 1000 × 1000 km.
- The Pléiades point cloud has an "unknown" vertical datum in the OpenTopography metadata. This does not matter for building heights (surface minus ground from the same cloud), but it matters if I mix it with ICESat-2 or Copernicus DEM.
- Copernicus DEM is a surface model (with buildings and trees) on the EGM2008 geoid. I don't use it as ground.

## References

Full list with links: [REFERENCES.md](REFERENCES.md).
