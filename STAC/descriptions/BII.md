Biodiversity Intactness Index (BII) around oil-palm mills in Indonesia and Malaysia for 2020 and 2021, produced by LEON Pilot 2 (Agrifood Land Conversion).

The BII is the average abundance of a large and diverse set of organisms in a given area, relative to their reference populations (Scholes and Biggs, 2005). Here it is the product of two modelled ratios, each relative to primary vegetation with full tree cover: total abundance, and compositional similarity measured by the balanced Bray–Curtis index. The models are fitted to PREDICTS studies from the region (Hudson et al., 2014) and projected onto the pilot's bias-corrected land cover, with the Forest Landscape Integrity Index used to split tree cover into primary and secondary vegetation. Each layer covers a 25 km buffer around one Universal Mill List mill. The mills are those disclosed by Danone, Nestlé, Ferrero, PepsiCo, and Wilmar.

## Data

- One single-band GeoTIFF per mill and year, named with the Universal Mill List identifier, for example `PO1000000052`.
- Rasters are grouped by year (`2020` and `2021`). This collection uses the April 2026 run (1,618 mills).
- Data type `float32`; nodata is `NaN`.
- About 100 m (bias-corrected WorldCover aggregated by a factor of 10). CRS EPSG:4326 (WGS 84).

## Interpretation

A value close to 1 means the cell is close to the primary-vegetation reference. Lower values mean a larger modelled loss of abundance and compositional similarity.

## Known limitations

- The models were calibrated on Southeast Asian PREDICTS studies and are not portable without recalibration on local biodiversity data.
- Land-use classes from WorldCover are matched to PREDICTS classes by rule, including treating mangroves and herbaceous wetland as primary vegetation and shrubland, grassland, and bare ground as young secondary vegetation.
- Tree-cover amount enters the model as one percentage for the whole mill buffer, not as a value that varies between cells.
- These layers are screening indicators for mill surroundings. They are not a compliance determination.
