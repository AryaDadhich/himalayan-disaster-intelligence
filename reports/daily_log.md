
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
