Annual fire occurrence for Indonesia and Malaysia for 2001–2024, produced by LEON Pilot 2 (Agrifood Land Conversion).

Each layer is an annual burned-area mask from MODIS MCD64A1 v6.1 BurnDate. A pixel is burned if any month in that year has a detected burn, and unburned otherwise. The masks give long-term fire context for oil-palm supply landscapes. They do not keep the day of the burn.

## Data

- One single-band Cloud Optimized GeoTIFF per year, covering Indonesia and Malaysia together, named `mcd64a1_burn_any_<year>_idn_mys_cog`.
- Data type `uint8`. Value `1` means burned at least once in the year; value `0` means not burned. `0` is a valid observation, not nodata.
- About 500 m. CRS EPSG:4326 (WGS 84).

## Known limitations

- Detection is more reliable for large, contiguous fires. Small or low-intensity fires, and fires under persistent smoke or cloud, can be missed.
- The annual mask drops sub-annual timing.
- The product is retrospective. It is not a near-real-time alert.
