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
- The field heights in `almaty_field_heights_amey2021.csv` are copied from Figure S7, not computed by me.
  They equal the vertical distance in Table S5 plus about 1.8 m (1.82 m on average), which must be the
  height of the device above the ground. The authors don't give this number, so 1.8 m is my estimate.
  I only need it for the extra checks that start from the single shots (ground-adjusted height, roof check).
- Building 4, SE corner repeat: Table S5 gives a horizontal distance of 74 m, but 85.7 m slope and 17.1 m vertical give 84 m, close to the first shot at this corner (84.2 m). I use 84.0.
- The table gives no error for the field heights. This is a small check set, not a full reference.
