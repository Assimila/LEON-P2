Annual above-ground biomass for Indonesia and Malaysia for 2015–2022, produced by LEON Pilot 2 (Agrifood Land Conversion).

The layers are mosaics of ESA CCI Biomass v6.0, exported at 100 m. They provide carbon-stock context for land conversion in oil-palm supply landscapes. Each file carries the biomass estimate and its uncertainty.

## Data

- One two-band Cloud Optimized GeoTIFF per year, covering Indonesia and Malaysia together, named `agb_<year>_idn_mys_cog`.
- Band 1 is above-ground biomass (`AGB`), band 2 is its standard deviation (`AGB_SD`). Units are megagrams per hectare.
- Data type `float32`; nodata is `-9999`. Zeros in the biomass band were exported as nodata.
- About 100 m. CRS EPSG:4326 (WGS 84).

## Known limitations

- Relative error is under 20% above 50 Mg ha⁻¹, and about ±10 Mg ha⁻¹ below that. The product has a positive bias around 50–100 Mg ha⁻¹ and a negative bias above 250 Mg ha⁻¹, where dense tropical forest saturates the signal.
- Means in high-biomass landscapes are likely underestimates. Read the biomass band together with the standard-deviation band.
