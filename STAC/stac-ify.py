"""
Create a STAC catalogue for the LEON Pilot 2 output experimental dataset,
for inclusion in the ESA Project Results Repository (PRR).
"""

import datetime
import os
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

import pystac
import rasterio as rio
import utils
from pystac.extensions.classification import Classification
from pystac.layout import CustomLayoutStrategy
from rio_cogeo.cogeo import cog_validate
from rio_stac.stac import create_stac_item

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data"
STAC_DIR = SCRIPT_DIR / "STAC"
DESCRIPTIONS_DIR = SCRIPT_DIR / "descriptions"
THUMBNAILS_DIR = SCRIPT_DIR / "thumbnails"
THUMBNAIL_NAME = "thumbnail.png"

CATALOG_ID = "leon-p2"
CATALOG_TITLE = "LEON Pilot 2 - Agrifood Land Conversion"
CATALOG_DESCRIPTION = (
    "Output experimental dataset of LEON Pilot 2: bias-corrected land cover, "
    "above-ground biomass, fire occurrence, and Biodiversity Intactness Index "
    "for Indonesia and Malaysia."
)
KEYWORDS = [
    "oil palm",
    "land cover",
    "above-ground biomass",
    "fire",
    "biodiversity intactness index",
    "indonesia",
    "malaysia",
]

LICENSE = "CC-BY-NC-4.0"

OSC_PROJECT = "LEON"
OSC_PROJECT_DESCRIPTION = (DESCRIPTIONS_DIR / "LEON.md").read_text()
OSC_PROJECT_WEBSITE = "https://www.leon-naturefinance.org/"
OSC_INITIATIVE = "apex"
OSC_CONTRACT_NUMBER = "4000146275/24/I-NS"
OSC_MISSIONS = [
    "sentinel-1",  # WorldCover; Global Oil Palm year of planting
    "sentinel-2",  # WorldCover; Global Oil Palm year of planting
    "alos",  # ESA CCI Biomass
    "terra",  # MODIS MCD64A1 burned area
    "aqua",  # MODIS MCD64A1 burned area
    "landsat-8",  # Forest Landscape Integrity, used by BII
]

PROCESSING_DATETIME = datetime.datetime(2026, 4, 1, tzinfo=datetime.timezone.utc)

SCIENTIFIC_PUBLICATIONS: list[utils.scientific_ext.Publication] = []

# Allowed themes in the PRR are
# `athmosphere`,`cryosphere`,`land`,`magntosphere-ionosphere`,`oceans`,`solid-earth`
THEMES: list[utils.themes_ext.ThemeObject] = [
    utils.themes_ext.ThemeObject(
        # scheme as instructed by https://github.com/stac-extensions/osc/tree/v1.0.0#themes
        scheme="https://github.com/stac-extensions/osc#theme",
        concepts=[
            utils.themes_ext.ThemeConcept(
                id="land",
            )
        ],
    )
]

# Land cover is a surface-type flag. area_type is the CF name for that.
LAND_COVER_CF: list[utils.cf_ext.CFObject] = [
    utils.cf_ext.CFObject(name="area_type"),
]
# CF has no standard name for above-ground biomass. This is the closest
# mass-per-area carbon stock (canonical unit kg m-2). Mg ha-1 is
# dimensionally equivalent. These layers are above-ground biomass only,
# not litter, soil, or harvested products.
AGB_CF: list[utils.cf_ext.CFObject] = [
    utils.cf_ext.CFObject(
        name=(
            "mass_content_of_carbon_in_vegetation_and_litter_and_soil_"
            "and_forestry_and_agricultural_products"
        ),
        unit="Mg ha-1",
    )
]
# Annual mask: 1 if the cell burned at least once, else 0.
FIRE_CF: list[utils.cf_ext.CFObject] = [
    utils.cf_ext.CFObject(name="burned_area_fraction", unit="1"),
]
# No CF standard name exists for the Biodiversity Intactness Index.
# area_fraction is the closest: a dimensionless fraction of a reference
# (canonical unit 1). BII is abundance and compositional similarity
# relative to primary vegetation, not an area fraction.
BII_CF: list[utils.cf_ext.CFObject] = [
    utils.cf_ext.CFObject(name="area_fraction", unit="1"),
]

# Colour hints are the ESA WorldCover legend.
LAND_COVER_CLASSES: list[Classification] = [
    Classification.create(value=0, name="nodata", title="No data", nodata=True),
    Classification.create(
        value=10, name="tree_cover", title="Tree cover", color_hint="006400"
    ),
    Classification.create(
        # this is a custom pilot class
        value=11,
        name="oil_palm",
        title="Oil palm",
        color_hint="C4A000",  # gold
    ),
    Classification.create(
        value=20, name="shrubland", title="Shrubland", color_hint="FFBB22"
    ),
    Classification.create(
        value=30, name="grassland", title="Grassland", color_hint="FFFF4C"
    ),
    Classification.create(
        value=40, name="cropland", title="Cropland", color_hint="F096FF"
    ),
    Classification.create(
        value=50, name="built_up", title="Built-up", color_hint="FA0000"
    ),
    Classification.create(
        value=60,
        name="bare_or_sparse_vegetation",
        title="Bare or sparse vegetation",
        color_hint="B4B4B4",
    ),
    Classification.create(
        value=70, name="snow_and_ice", title="Snow and ice", color_hint="F0F0F0"
    ),
    Classification.create(
        value=80,
        name="permanent_water_bodies",
        title="Permanent water bodies",
        color_hint="0064C8",
    ),
    Classification.create(
        value=90,
        name="herbaceous_wetland",
        title="Herbaceous wetland",
        color_hint="0096A0",
    ),
    Classification.create(
        value=95, name="mangroves", title="Mangroves", color_hint="00CF75"
    ),
    Classification.create(
        value=100,
        name="moss_and_lichen",
        title="Moss and lichen",
        color_hint="FAE6A0",
    ),
]

FIRE_CLASSES: list[Classification] = [
    Classification.create(value=0, name="not_burned", title="Not burned"),
    Classification.create(value=1, name="burned", title="Burned"),
]

PROVIDERS: list[pystac.Provider] = [
    pystac.Provider(
        name="Global Canopy",
        roles=[pystac.ProviderRole.PROCESSOR],
        url="https://globalcanopy.org/",
    ),
    pystac.Provider(
        name="International Institute for Applied Systems Analysis",
        roles=[pystac.ProviderRole.PROCESSOR],
        url="https://iiasa.ac.at/",
    ),
]

# BII rasters come only from
# data/Biodiversity_Intactness_Index_experimental_output_dataset/04_2026/
# Ignore the earlier 02_2026/ folder.
BII_RASTER_DIR = (
    DATA_DIR
    / "Biodiversity_Intactness_Index_experimental_output_dataset"
    / "04_2026"
    / "BII_gridded_rasters"
)

LAND_COVER_RE = re.compile(r"^worldcover_(?P<year>\d{4})_idn_mys_bias_oilpalm_cog$")
AGB_RE = re.compile(r"^agb_(?P<year>\d{4})_idn_mys_cog$")
FIRE_RE = re.compile(r"^mcd64a1_burn_any_(?P<year>\d{4})_idn_mys_cog$")


@dataclass(frozen=True)
class Tile:
    path: Path
    item_id: str
    year: int


def _tiles_from_pattern(directory: Path, pattern: re.Pattern[str]) -> list[Tile]:
    tiles: list[Tile] = []
    for path in sorted(directory.glob("*.tif")):
        match = pattern.match(path.stem)
        if match is None:
            print(
                f"Unexpected file name {path.name}, expected {pattern.pattern}",
                file=sys.stderr,
            )
            raise SystemExit(1)
        tiles.append(
            Tile(
                path=path,
                item_id=path.stem,
                year=int(match.group("year")),
            )
        )
    return tiles


def land_cover_tiles() -> list[Tile]:
    return _tiles_from_pattern(DATA_DIR / "deforestation", LAND_COVER_RE)


def agb_tiles() -> list[Tile]:
    return _tiles_from_pattern(DATA_DIR / "above-ground biomass", AGB_RE)


def fire_tiles() -> list[Tile]:
    return _tiles_from_pattern(DATA_DIR / "Fire Incidence", FIRE_RE)


def bii_tiles() -> list[Tile]:
    tiles: list[Tile] = []
    for year in (2020, 2021):
        year_dir = BII_RASTER_DIR / str(year)
        for path in sorted(year_dir.glob("*.tif")):
            tiles.append(Tile(path=path, item_id=f"{path.stem}_{year}", year=year))
    return tiles


def copy_collection_thumbnail(collection_id: str) -> None:
    """Copy a collection thumbnail from thumbnails/ into STAC/{collection_id}/"""
    src = THUMBNAILS_DIR / f"{collection_id}.png"
    out_path = STAC_DIR / collection_id / THUMBNAIL_NAME
    out_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, out_path)


def check_cog(path: Path, verbose: bool = True) -> bool:
    """Return True if the file is a valid COG."""
    is_valid, errors, warnings = cog_validate(path, quiet=True)
    if verbose:
        if not is_valid:
            print(f"NOT A VALID COG: {path}")
        for error in errors:
            print(f"> ERROR: {error}")
        for warning in warnings:
            print(f"> WARNING: {warning}")
    return is_valid


def build_item(
    tile: Tile,
    band_names: list[str],
    spatial_resolution: int,
    classes: list[Classification] | None = None,
) -> pystac.Item:
    relative = quote(tile.path.relative_to(DATA_DIR).as_posix(), safe="/")
    asset_href = f"../../../data/{relative}"
    start = datetime.datetime(tile.year, 1, 1, tzinfo=datetime.timezone.utc)
    end = datetime.datetime(
        tile.year, 12, 31, 23, 59, 59, tzinfo=datetime.timezone.utc
    )

    with rio.open(tile.path) as dataset:
        # we use rio-stac to scaffold a STAC Item
        # but rio-stac is hard-coded to older STAC extensions
        item = create_stac_item(
            source=dataset,
            id=tile.item_id,
            input_datetime=start,
            asset_roles=["data"],
            asset_href=asset_href,
            with_proj=True,
            with_raster=True,
            with_eo=False,
        )

    item = utils.migrate_stac_item.migrate_stac_item(item)

    # set temporal infomation to a time range
    item.datetime = None
    item.common_metadata.start_datetime = start
    item.common_metadata.end_datetime = end

    (asset,) = item.assets.values()
    if check_cog(tile.path) and asset.media_type == pystac.MediaType.GEOTIFF:
        asset.media_type = pystac.MediaType.COG

    bands = asset.extra_fields["bands"]
    if len(bands) != len(band_names):
        raise ValueError(
            f"{tile.path.name} has {len(bands)} bands, expected {len(band_names)}"
        )

    # STAC-REC-05 - asset title
    asset.title = tile.item_id

    # STAC-REC-05 - asset file:size, file:checksum
    asset.ext.add("file")
    asset.ext.file.size = tile.path.stat().st_size  # units: bytes
    asset.ext.file.checksum = utils.checksum.sha256_multihash(tile.path)

    for band, band_name in zip(bands, band_names, strict=True):
        # STAC-REC-08 - band name
        band["name"] = band_name
        # STAC-REC-10 - raster:spatial_resolution
        band["raster:spatial_resolution"] = spatial_resolution

    # STAC-REC-12 - classification extension for categorical data
    if classes is not None:
        asset.ext.add("classification")
        asset.ext.classification.apply(classes=classes)

    return item


def build_collection(
    *,
    collection_id: str,
    collection_title: str,
    band_names: list[str],
    spatial_resolution: int,
    osc_variables: list[str],
    cf_parameter: list[utils.cf_ext.CFObject],
    tiles: list[Tile],
    classes: list[Classification] | None = None,
) -> pystac.Collection:
    collection = pystac.Collection(
        id=collection_id,
        title=collection_title,
        description=(DESCRIPTIONS_DIR / f"{collection_id}.md").read_text(),
        # extent will be updated later
        extent=pystac.Extent(
            spatial=pystac.SpatialExtent([[-180.0, -90.0, 180.0, 90.0]]),
            temporal=pystac.TemporalExtent([[None, None]]),
        ),
        license=LICENSE,
        keywords=KEYWORDS,
        providers=PROVIDERS,
    )

    # MUST contain at least one asset named `thumbnail` with `thumbnail` role
    copy_collection_thumbnail(collection_id)
    collection.add_asset(
        "thumbnail",
        pystac.Asset(
            href=f"./{THUMBNAIL_NAME}",
            media_type=pystac.MediaType.PNG,
            roles=["thumbnail"],
        ),
    )

    # REQUIRED A list of extension identifiers the Collection implements.
    # Must contain the following extensions: OSC, Scientific, Processing, Themes, CF
    collection.stac_extensions.append(utils.osc_ext.SCHEMA_URI_V1_0_1)
    collection.stac_extensions.append(utils.scientific_ext.SCHEMA_URI)
    collection.stac_extensions.append(utils.processing_ext.SCHEMA_URI)
    collection.stac_extensions.append(utils.themes_ext.SCHEMA_URI)
    collection.stac_extensions.append(utils.cf_ext.SCHEMA_URI)

    # OSC extension
    collection.extra_fields["osc:type"] = "product"  # I guess "product", not "project"
    collection.extra_fields["osc:status"] = "completed"
    collection.extra_fields["osc:project"] = OSC_PROJECT
    collection.extra_fields["osc:project_description"] = OSC_PROJECT_DESCRIPTION
    collection.extra_fields["osc:project_website"] = OSC_PROJECT_WEBSITE
    collection.extra_fields["osc:initiative"] = OSC_INITIATIVE
    collection.extra_fields["osc:contract-number"] = OSC_CONTRACT_NUMBER
    collection.extra_fields["osc:variables"] = osc_variables
    collection.extra_fields["osc:missions"] = OSC_MISSIONS

    # Scientific extension
    collection.extra_fields["sci:publications"] = SCIENTIFIC_PUBLICATIONS

    # Processing extension
    # "processing:" fields are not recognised on a Collection
    # so put in Collection summaries as well.
    processing_datetime = PROCESSING_DATETIME.isoformat()
    collection.extra_fields["processing:datetime"] = processing_datetime
    collection.summaries.add("processing:datetime", [processing_datetime])
    # processing:version is optional

    # Themes extension
    collection.extra_fields["themes"] = THEMES

    # CF extension
    collection.extra_fields["cf:parameter"] = cf_parameter

    # 🐛 cf extension v0.2.0 bug 🐛
    # json schema for collection summaries uses `oneOf`, not `anyOf`.
    # If it matches 2+ conditions it fails!
    # The workaround is to set "cf:parameter" on collection summaries as well.
    collection.summaries.add("cf:parameter", cf_parameter)

    for tile in tiles:
        print(f"processing {tile.path}")
        item = build_item(
            tile,
            band_names=band_names,
            spatial_resolution=spatial_resolution,
            classes=classes,
        )
        collection.add_item(item)

    collection.update_extent_from_items()
    return collection


def stac_item_href(item: pystac.Item, parent_dir: str) -> str:
    """Path for each Item JSON when normalizing the STAC tree.

    Puts every item under an `items/` subfolder next
    to `collection.json`, named `{item.id}.json`.

    Args:
        item: The STAC Item
        parent_dir: Absolute directory of the parent Collection on disk

    Returns:
        Absolute path to `items/<item.id>.json` under `parent_dir`.
    """
    return os.path.join(parent_dir, "items", f"{item.id}.json")


def write_prr_collection(collection: pystac.Collection) -> None:
    """Downgrade the OSC extension from v1.0.1 to v1.0.0.

    Then write `collection.PRR.json` alongside `collection.json`.
    Does not mutate the collection passed in.
    """
    self_href = collection.get_self_href()
    if self_href is None:
        raise ValueError(f"{collection.id} has no self href")
    prr = collection.clone()
    utils.osc_ext.downgrade_osc_schema(prr)

    # The PRR does not preserve STAC hierarchy.
    # Ensure that we have project attribution in the keywords.
    if "LEON Pilot 2" not in prr.keywords:
        prr.keywords.append("LEON Pilot 2")

    prr.save_object(
        include_self_link=False,
        dest_href=str(Path(self_href).with_name("collection.PRR.json")),
    )


def main() -> None:
    # clean up everything in STAC_DIR
    for path in STAC_DIR.glob("*"):
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()

    STAC_DIR.mkdir(parents=True, exist_ok=True)

    # root catalogue
    root = pystac.Catalog(
        id=CATALOG_ID,
        title=CATALOG_TITLE,
        description=CATALOG_DESCRIPTION,
        catalog_type=pystac.CatalogType.SELF_CONTAINED,
    )

    land_cover = build_collection(
        collection_id="land-cover",
        collection_title="Bias-corrected land cover",
        band_names=["land_cover"],
        spatial_resolution=10,
        osc_variables=["Land cover"],
        cf_parameter=LAND_COVER_CF,
        tiles=land_cover_tiles(),
        classes=LAND_COVER_CLASSES,
    )
    root.add_child(land_cover)

    agb = build_collection(
        collection_id="agb",
        collection_title="Above-ground biomass",
        band_names=["AGB", "AGB_SD"],
        spatial_resolution=100,
        osc_variables=["Above-ground biomass"],
        cf_parameter=AGB_CF,
        tiles=agb_tiles(),
    )
    root.add_child(agb)

    fire = build_collection(
        collection_id="fire",
        collection_title="Fire occurrence",
        band_names=["burned"],
        spatial_resolution=500,
        osc_variables=["Fire occurrence"],
        cf_parameter=FIRE_CF,
        tiles=fire_tiles(),
        classes=FIRE_CLASSES,
    )
    root.add_child(fire)

    bii = build_collection(
        collection_id="BII",
        collection_title="Biodiversity Intactness Index (BII)",
        band_names=["BII"],
        spatial_resolution=100,
        osc_variables=["Biodiversity intactness index"],
        cf_parameter=BII_CF,
        tiles=bii_tiles(),
    )
    root.add_child(bii)

    root.normalize_hrefs(
        str(STAC_DIR), strategy=CustomLayoutStrategy(item_func=stac_item_href)
    )
    root.validate_all()
    root.save()

    # Write a copy of each Collection that cites the OSC v1.0.0 schema.
    # That copy fails its own schema, which is what the PRR specification requires.
    for child in root.get_children():
        if isinstance(child, pystac.Collection):
            write_prr_collection(child)


if __name__ == "__main__":
    main()
