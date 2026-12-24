
# Daily Project Log – 17 November 2026

## Project
Himalayan Disaster Intelligence

## Objective
Set up the initial geospatial data pipeline for satellite-based landslide monitoring and disaster impact assessment in the Himalayan region.

## Study Area
Kullu district, Himachal Pradesh, India.

## Study Period
1 July 2023 – 1 October 2023.

## Work Completed

### 1. Development Environment
- Set up Python virtual environment.
- Installed required geospatial and data-processing libraries.
- Created the initial project directory structure.

### 2. Google Earth Engine
- Configured Google Earth Engine authentication.
- Registered and initialised the Earth Engine project.
- Accessed Sentinel-2 Surface Reflectance imagery.

### 3. Satellite Data Acquisition
- Dataset: COPERNICUS/S2_SR_HARMONIZED.
- Generated a median composite for the study period.
- Applied cloud and pixel-quality masking using the Sentinel-2 Scene Classification Layer.
- Exported a six-band GeoTIFF to Google Drive.
- Bands: B2, B3, B4, B8, B11 and B12.
- Export resolution: 20 metres.
- CRS: EPSG:32643.

### 4. Raster Quality Assessment
- Inspected raster dimensions, coordinate system and spatial resolution.
- Checked valid, NaN and infinite pixels.
- Examined minimum, maximum, mean and percentile values.
- Observed approximately 48.03% valid pixels across the rectangular raster extent.

### 5. Geospatial Processing
- Calculated NDVI (Normalised Difference Vegetation Index).
- Calculated NDMI (Normalised Difference Moisture Index).
- Saved both indices as separate bands in a processed GeoTIFF.

### 6. Visualisation
- Generated true-colour satellite imagery.
- Generated false-colour satellite imagery.
- Generated separate NDVI and NDMI maps.

## Outputs

- data/raw/kullu_sentinel2_2023.tif
- data/processed/kullu_indices_2023.tif
- outputs/kullu_satellite_visualization.png
- outputs/kullu_ndvi.png
- outputs/kullu_ndmi.png
- outputs/metadata.json

## Pending Validation
- Visually inspect NDVI and NDMI maps.
- Investigate valid-pixel coverage within the actual district boundary.
- Review unusual pixel values and spatial patterns.

## Next Steps
- Obtain elevation and terrain data.
- Derive slope and other terrain characteristics.
- Identify reliable historical landslide inventories.
- Evaluate suitable pre-event and post-event satellite imagery.

## Important Limitation
The current imagery is a seasonal median composite, not an event-specific pre-event/post-event pair. It does not independently identify or predict landslides.

---

# Daily Project Log – 11 December 2026

## Focus
Narrowed the project to one question: how fast is Ghepang Ghat (Gepang Gath) glacial lake in Lahaul & Spiti growing?

## Work completed
- Rewrote the README around the glacial lake question and explained the 48% valid-pixel result from the Kullu export.
- Added `src/hdi/glacial_lake_timeseries.py`: per-year Sentinel-2 MNDWI water mask (15 Aug – 15 Oct), SCL cloud masking, a slope filter, and the water body touching a seed point on the lake.
- Checked the seed point in the Earth Engine Code Editor. The first point sat on the lake boundary, so I moved it to (77.2212, 32.5253), inside the older part of the lake near the moraine-dam end, which is water in every year.

## Result
- Trend over 2016–2025: **−0.12 ha/year**, so basically flat and slightly shrinking.
- This disagrees with ISRO (about +1.96 ha/year) and IIT Mandi (around 244,000 m² of expansion). The lake is almost certainly not shrinking, so the problem is probably in my method.

## Hypothesis
The slope filter (keep water only where slope < 10°) uses the SRTM DEM, acquired in February 2000. At that time the area the lake has since grown into was still glacier ice, which appears steep in the DEM. So the filter may be removing exactly the new lake area.

---

# Daily Project Log – 24 December 2026

## Work completed
- Turned the slope filter off by default; `--max-slope 10` reproduces the old run.
- Added `--sensitivity`: runs MNDWI thresholds 0.0 / 0.1 / 0.2, with and without the slope filter, and saves a comparison table and chart.
- Added quality flags: a year with fewer than 3 scenes, or lake pixels with fewer than 2 clear observations, is left out of the trend.
- Added a Theil–Sen trend next to least squares, so one bad year can't swing the result.
- The script now saves each year's lake outline (`lake_outlines.geojson`), draws all good years' shorelines on one map, and puts the outline on a true-colour image for each year.
- Tested the trend maths and all the charts on made-up numbers; the Earth Engine parts still need a real run.

## To do next
- Run the main script and `--sensitivity`.
- Check every image in `outputs/lake_masks/` for shadows attached to the shoreline.
- Write down whether turning off the slope filter turns the trend positive, and how close it gets to ISRO's figure.
