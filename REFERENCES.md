# References

## Data I use

- Zhu, X. X., Chen, S., Zhang, F., Shi, Y., & Wang, Y. (2025). GlobalBuildingAtlas: an open global and complete dataset of building polygons, heights and LoD1 3D models. *Earth System Science Data*, 17(12), 6647–6668. https://doi.org/10.5194/essd-17-6647-2025
- Che, Y., Li, X., Liu, X., Wang, Y., Liao, W., Zheng, X., Zhang, X., Xu, X., Shi, Q., Zhu, J., Zhang, H., Yuan, H., & Dai, Y. (2024). 3D-GloBFP: the first global three-dimensional building footprint dataset. *Earth System Science Data*, 16, 5357–5374. https://doi.org/10.5194/essd-16-5357-2024 (data: version 4, Zenodo record 15487006)
- Pesaresi, M., & Politis, P. (2023). GHS-BUILT-H R2023A – GHS building height, derived from AW3D30, SRTM30, and Sentinel-2 composite (2018). European Commission, Joint Research Centre. https://doi.org/10.2905/85005901-3A49-48DD-9D19-6261354F56FE
- European Commission, Joint Research Centre (2024). GHS Urban Centre Database R2024A (GHS-UCDB), version 1.2. Used for city outlines.
- Amey, R., Watson, C. S., Elliott, J., & Walker, R. (2021). Almaty city, Kazakhstan, 2017, derived from Pleiades tristereo imagery (30 July 2017). Distributed by OpenTopography, dataset OTDS.022021.32643.3. https://doi.org/10.5069/G9H41PMP
- Watson, C. S., Elliott, J. R., Amey, R. M. J., & Abdrakhmatov, K. E. (2022). Analyzing satellite-derived 3D building inventories and quantifying urban growth towards active faults: a case study of Bishkek, Kyrgyzstan. *Remote Sensing*, 14(22), 5790. https://doi.org/10.3390/rs14225790 (data: https://doi.org/10.5281/zenodo.6619130)
- Amey, R. M. J., Elliott, J. R., Hussain, E., Walker, R., Pagani, M., Silva, V., Abdrakhmatov, K. E., & Watson, C. S. (2021). Significant seismic risk potential from buried faults beneath Almaty City, Kazakhstan, revealed from high-resolution satellite DEMs. *Earth and Space Science*, 8(9), e2021EA001664. https://doi.org/10.1029/2021EA001664 (field heights of 15 buildings, Supporting Information Table S5 and Figure S7)
- European Space Agency. Copernicus DEM, GLO-30 (30 m global digital elevation model). https://doi.org/10.5270/ESA-c5d3d65 (used only for terrain slope)

## Methods

- Pesaresi, M., et al. (2024). Advances on the Global Human Settlement Layer by joint assessment of Earth observation and population survey data. *International Journal of Digital Earth*, 17(1). https://doi.org/10.1080/17538947.2024.2390454
- Zhang, W., Qi, J., Wan, P., Wang, H., Xie, D., Wang, X., & Yan, G. (2016). An easy-to-use airborne LiDAR data filtering method based on cloth simulation. *Remote Sensing*, 8(6), 501. https://doi.org/10.3390/rs8060501 (CSF ground filter)
- Bland, J. M., & Altman, D. G. (1986). Statistical methods for assessing agreement between two methods of clinical measurement. *The Lancet*, 327(8476), 307–310.
- PDAL contributors. PDAL: Point Data Abstraction Library. https://pdal.io

## Related work (not used as data)

- de Beurs, K., Hicks, D., & Bazarkulova, D. (2026). Investigating the influence of 3D urban morphology on land surface temperature in Central Asian cities. EGU General Assembly 2026, EGU26-10904. https://doi.org/10.5194/egusphere-egu26-10904
  This study links 3D city form with land surface temperature in nine Central Asian cities. I do not use its data or results. It is the reason I left the heat-island question out of this project and focus on how good the building heights themselves are.
- Olagunju, S. O., Sharipova, A., Serikkyzy, A., Satybaldiyeva, D., Varol, H. A., & Karaca, F. (2026). Global flood vulnerability model: building-level assessment using multi-source remote sensing. *Remote Sensing*, 18(9), 1425. https://doi.org/10.3390/rs18091425
  A flood vulnerability model that takes building heights from GlobalBuildingAtlas, with Astana among the training cities and an application in Kazakhstan. An example of these height products already being used as input for hazard work in the region.
