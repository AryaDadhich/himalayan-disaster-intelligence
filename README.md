# Himalayan Disaster Intelligence

A geospatial and remote-sensing project focused on understanding and
monitoring disaster-related environmental changes in the Indian
Himalayan region, beginning with Kullu district, Himachal Pradesh.

> **Project status (30 November 2026):** Initial Google Earth Engine
> setup and Sentinel-2 exploration have been completed. A Kullu
> Sentinel-2 raster has been exported and inspected locally, and
> NDVI/NDMI visualisations have been generated. The project is currently
> in the data-understanding and exploration stage; a validated
> disaster-detection or forecasting system has **not** yet been built.

## 1. Motivation

The project is motivated by the need to better understand environmental
hazards in the Himalayan region, where terrain, changing climate
conditions, intense rainfall, snow and glacier processes, and
land-surface changes can contribute to disaster risk.

The project owner's interest in disaster management is also grounded in
a personal experience of being rescued in the mountains during a
calamity and seeing the challenges faced by local communities.

The longer-term aim is to build a credible, data-backed geospatial
portfolio project that explores how satellite observations and
complementary environmental datasets can support disaster intelligence.

## 2. Initial study area

-   **Initial area of interest (AOI):** Kullu district, Himachal
    Pradesh, India.
-   **Boundary source used in Earth Engine:** `FAO/GAUL/2015/level2`.
-   **Selection logic:** Filter the administrative boundaries for India,
    Himachal Pradesh, and Kullu, then use the selected feature's
    geometry as the AOI.
-   **Longer-term geographic ambition:** Expand to a clearly defined
    Himalayan mountain-region boundary. State/district boundaries alone
    are not a precise representation of the Himalayan mountain belt, so
    a defensible regional boundary will need to be selected before
    making region-wide claims.

Kullu is being used as a manageable starting area while the imagery,
bands, spatial coverage, and processing workflow are understood.

## 3. Data and tools

### Satellite imagery

**Google Earth Engine collection:** `COPERNICUS/S2_SR_HARMONIZED`

This is the Sentinel-2 Level-2A surface-reflectance image collection. It
is global, but Earth Engine filters it to the chosen AOI and date range.
The project does not need to download the global collection.

The current Code Editor exploration uses: - AOI: Kullu district. - Date
range: 1 October 2023 to 1 November 2023 (end date exclusive in Earth
Engine). - Scene-level filter: `CLOUDY_PIXEL_PERCENTAGE < 60`. - A
median composite made from the filtered collection. - A first-image
inspection using `s2.first()`.

During the current exploration, the Console reported **29 images** for
the October 2023 query. This count is tied to the exact AOI, date range,
and filters above; it may change if any of these are changed.

### Bands explored

  -----------------------------------------------------------------------------
  Band                        Approximate resolution Common use
  --------------------- ---------------------------- --------------------------
  B2 -- Blue                                    10 m Visible blue;
                                                     water/atmospheric and
                                                     surface context

  B3 -- Green                                   10 m Visible green; vegetation
                                                     and land-cover context

  B4 -- Red                                     10 m Visible red; vegetation
                                                     and land-cover context

  B8 -- Near infrared                           10 m Vegetation response and
                                                     vegetation indices

  B11 -- SWIR                                   20 m Moisture and
                                                     surface-characterisation
                                                     applications

  B12 -- SWIR                                   20 m Moisture, snow and
                                                     surface-characterisation
                                                     applications
  -----------------------------------------------------------------------------

The Code Editor has been used to view: - **True colour RGB:** B4, B3,
B2. - **False colour:** B8, B4, B3. - **SWIR composite:** B12, B8, B4.

Sentinel-2 surface-reflectance values are stored with a scale factor;
visualisation `min`/`max` settings are display stretches, not a change
to the underlying data.

### Tools used

-   Google Earth Engine Code Editor and Earth Engine Python API
-   Python
-   VS Code with PowerShell
-   Git Bash / GitHub
-   Python virtual environment (`.venv`)
-   Rasterio, NumPy, Matplotlib and the geospatial Python stack listed
    in the project requirements

## 4. Work completed so far

### Environment and Earth Engine setup

-   Created the local project folder: `himalayan-disaster-intelligence`.
-   Set up a Python virtual environment (`.venv`) and worked through
    Windows PowerShell activation/setup issues.
-   Created/configured the Google Cloud / Earth Engine project with
    project ID `himalayan-di`.
-   Completed Earth Engine registration/authentication after initially
    encountering a 403 project-registration error.
-   Connected the local Python workflow to Earth Engine.

### Kullu AOI and Sentinel-2 export

-   Selected Kullu district from the FAO GAUL level-2 administrative
    boundaries in Earth Engine.
-   Exported a Sentinel-2 2023 image for Kullu from Earth Engine to
    Google Drive.
-   Downloaded the exported GeoTIFF into the project's `raw` data area
    as `kullu_sentinel2_2023.tif`.

### Local raster inspection

The raster quality inspection reported:

  Property                                             Observed value
  ---------------------------------------------------- ----------------------
  Dimensions                                           4,427 × 5,922 pixels
  CRS                                                  EPSG:32643
  Pixel size                                           20 m × 20 m
  Number of bands                                      6
  Valid-pixel percentage reported for Blue/Green/Red   48.03%
  Valid pixels (per reported check)                    12,591,691
  NaN pixels (per reported check)                      13,625,003
  Infinite pixels                                      0

The first three bands checked had substantial NoData/NaN coverage. This
is a data-quality observation to investigate, not by itself proof that
the export is unusable. The exact masking, band selection, and export
settings should be checked before using the raster for analysis.

### Index visualisations

Ran:

``` powershell
python src/hdi/visualize_indices.py
```

The script successfully generated:

-   `outputs/kullu_ndvi.png`
-   `outputs/kullu_ndmi.png`

The user also updated `daily_log.md` with the work completed that day.

NDVI is commonly calculated as `(NIR - Red) / (NIR + Red)`. NDMI is
commonly calculated as `(NIR - SWIR) / (NIR + SWIR)`. The exact band
mapping and NoData handling should be confirmed in
`src/hdi/visualize_indices.py` before interpreting the output
quantitatively.

### Earth Engine Code Editor exploration

A separate exploratory script has been used to understand the global
Sentinel-2 collection as filtered to Kullu:

1.  Load `COPERNICUS/S2_SR_HARMONIZED`.
2.  Filter by Kullu geometry.
3.  Filter to October 2023.
4.  Filter scenes using `CLOUDY_PIXEL_PERCENTAGE < 60`.
5.  Print the collection, collection size, and first image.
6.  Create `s2.median().clip(roi)`.
7.  Add true-colour, false-colour, and SWIR map layers.
8.  Inspect the first image's bands and properties in the Console.
9.  Compare an individual image with the median composite.

In the Code Editor screenshot, the first image object showed 26 bands
and 101 properties. These are the object details displayed for that
returned image, not a summary of all 29 images.

## 5. Current project structure

The following paths have been used or observed during the work. This is
a working snapshot, not a guarantee that every file currently exists or
that the list is exhaustive.

``` text
himalayan-disaster-intelligence/
├── .venv/
├── raw/
│   └── kullu_sentinel2_2023.tif
├── processed/
├── outputs/
│   ├── kullu_ndvi.png
│   └── kullu_ndmi.png
├── scripts/
│   └── authenticate_gee.py
├── src/
│   └── hdi/
│       └── visualize_indices.py
├── daily_log.md
├── requirements.txt
└── .gitignore
```

The Earth Engine Code Editor script is a separate cloud-side script
unless it is explicitly saved/exported into this repository.

Keep credentials and local environment files (such as `.env`) out of
version control. The `.venv` directory and large raw data files should
also be handled intentionally in `.gitignore`/Git LFS or documented
storage rather than committed blindly.

## 6. Running the existing local index visualisation

From the repository root, activate the virtual environment in PowerShell
if it is not already active, install dependencies if needed, and run:

``` powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python src/hdi/visualize_indices.py
```

The script's expected outputs, based on the last successful run, are:

``` text
outputs/kullu_ndvi.png
outputs/kullu_ndmi.png
```

If the script expects a particular input path, confirm that path in the
script before running it.

## 7. Important interpretation notes

-   The Sentinel-2 collection is global. `filterBounds(roi)` limits the
    selected images to those intersecting the AOI; it does not download
    the entire global archive.
-   An `Image` is one satellite observation. An `ImageCollection` is a
    collection of observations. A composite is a derived image created
    by combining observations.
-   `s2.median()` calculates a per-pixel median across the images in the
    collection. The composite can cover more of the AOI than any one
    individual image.
-   Individual Sentinel-2 granules/tiles have their own footprints. One
    image may cover only part of Kullu.
-   `CLOUDY_PIXEL_PERCENTAGE` is a scene-level metadata filter. It does
    not remove clouds from every pixel. A pixel-level cloud/shadow mask
    is still needed for reliable analysis.
-   The number of images returned depends on the AOI, dates, and
    filters.
-   A visualisation stretch (`min`, `max`, `gamma`) changes how values
    are displayed, not the stored reflectance data.
-   A median composite is useful for exploration, but temporal analysis
    and disaster-change detection require carefully selected dates,
    consistent coverage, cloud/shadow masking, and comparable
    processing.

## 8. Planned work (not yet completed)

1.  **Confirm the local raster and index implementation**
    -   Verify band names/order, scale factors, NoData handling, and the
        exact NDVI/NDMI formulas in the Python script.
    -   Inspect the generated maps and confirm that the valid-data
        footprint makes sense.
2.  **Improve Sentinel-2 preprocessing**
    -   Implement pixel-level cloud and cloud-shadow masking.
    -   Choose consistent seasonal or event-based time windows.
    -   Check image counts and spatial coverage for each period.
    -   Avoid comparing pixels where valid observations are missing.
3.  **Understand and define the larger Himalayan AOI**
    -   Select a defensible Himalayan-region boundary.
    -   Keep Kullu as the initial test area while expanding only after
        the workflow is repeatable.
4.  **Add complementary geospatial datasets**
    -   Elevation and terrain derivatives (e.g., slope and aspect).
    -   Rainfall/precipitation observations.
    -   Historical landslide, flood, and other relevant disaster
        records.
    -   Other suitable satellite or environmental datasets, with source,
        date, resolution, and limitations documented.
5.  **Develop a disaster-intelligence analysis**
    -   Establish a clearly defined hazard/use case.
    -   Build interpretable baseline analyses before considering machine
        learning.
    -   Validate against reliable historical events/inventories and
        document uncertainty.
6.  **Make the project reproducible**
    -   Record data sources, filters, dates, parameters, and processing
        steps.
    -   Keep scripts, logs, and metadata versioned.
    -   Document large data files and how to regenerate them.

## 9. Project status summary

  Component                              Status
  -------------------------------------- -----------------------------
  Local project and Python environment   Set up
  Earth Engine authentication            Completed
  Kullu administrative AOI               Defined
  Kullu Sentinel-2 2023 export           Exported and downloaded
  Raster quality inspection              Initial check completed
  NDVI and NDMI map generation           Completed once successfully
  Sentinel-2 Code Editor exploration     In progress
  Pixel-level cloud/shadow masking       Planned
  Full Himalayan-region boundary         Not yet defined
  Terrain/rainfall/disaster datasets     Not yet integrated
  Validated hazard analysis/model        Not yet built

## 10. Data provenance

Record the following whenever new data is added:

-   Dataset name and provider
-   Earth Engine collection ID or source URL
-   AOI and boundary source/version
-   Acquisition date or date range
-   Spatial resolution and CRS
-   Bands/variables selected
-   Filters, masks, scale factors, and compositing method
-   Export parameters and file name
-   Known limitations and quality checks

This project is exploratory and research-oriented at this stage. Outputs
should not be represented as operational warnings, validated
predictions, or authoritative disaster-risk assessments until they have
been independently validated.
