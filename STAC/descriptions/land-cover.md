Bias-corrected land cover for Indonesia and Malaysia for 2020 and 2021, produced by LEON Pilot 2 (Agrifood Land Conversion).

Each layer is an ESA WorldCover map (v100 for 2020, v200 for 2021) in which pixels mapped as oil palm are recoded to a pilot-specific class. Oil palm comes from the Global Oil Palm year-of-planting layer for 2021 (Descals et al., 2024). A pixel is set to class 11 where that year of planting is greater than 0 and on or before the map year. The correction reduces confusion between mature oil-palm canopy and forest. In this pilot, forest is WorldCover tree cover (10) plus mangroves (95); every other class, including oil palm, is treated as non-forest.

## Data

- One single-band Cloud Optimized GeoTIFF per year, covering Indonesia and Malaysia together, named `worldcover_<year>_idn_mys_bias_oilpalm_cog`.
- Data type `uint8`, categorical; nodata is `0`.
- About 10 m. CRS EPSG:4326 (WGS 84).

## Classes

- **Tree cover** — 10
- **Oil palm** — 11 (pilot class; not part of ESA WorldCover)
- **Shrubland** — 20
- **Grassland** — 30
- **Cropland** — 40
- **Built-up** — 50
- **Bare or sparse vegetation** — 60
- **Snow and ice** — 70
- **Permanent water bodies** — 80
- **Herbaceous wetland** — 90
- **Mangroves** — 95
- **Moss and lichen** — 100

## Known limitations

- WorldCover is available for 2020 and 2021 only, so land-cover change in this pilot is limited to 2020–2021.
- The 2020 and 2021 maps come from different WorldCover algorithm versions, so some apparent change is version noise. Quantitative accuracy against an independent reference has not been computed for this correction.
- The oil-palm recoding was evaluated for Indonesia and Malaysia.
