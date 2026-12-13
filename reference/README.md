# Field heights of 15 buildings in Almaty

Taken from the Supporting Information of:

Amey, R. M. J., Elliott, J. R., Hussain, E., Walker, R., Pagani, M., Silva, V., Abdrakhmatov, K. E., & Watson, C. S. (2021).
Significant seismic risk potential from buried faults beneath Almaty City, Kazakhstan, revealed from high-resolution satellite DEMs.
*Earth and Space Science*, 8, e2021EA001664. https://doi.org/10.1029/2021EA001664 (CC BY 4.0)

- `almaty_field_heights_amey2021.csv`: one height per building, as given in their Figure S7.
- `almaty_field_measurements_amey2021.csv`: every laser range finder shot from their Table S5.

Things to keep in mind:

- The x/y in Table S5 is where the person stood (GNSS point, UTM 43N), not the building itself.
  The corner can be placed with the horizontal distance and azimuth, but the azimuth comes from
  the device's compass, so it is probably magnetic, not true north (about 5° apart in Almaty).
- Field height = vertical distance + height of the device above the ground. The device height
  is not given in the table; comparing with Figure S7 it is about 1.5-2 m.
- The authors give the field error as about ±0.6 m. This is a small check set, not a full reference.
