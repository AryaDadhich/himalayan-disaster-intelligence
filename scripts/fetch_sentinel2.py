
import os
import json
import ee
import requests

from dotenv import load_dotenv
from pathlib import Path

# --------------------------------------------------
# 1. INITIALISE PROJECT
# --------------------------------------------------

load_dotenv()

PROJECT_ID = os.getenv("EE_PROJECT_ID")

if not PROJECT_ID:
    raise ValueError("Add EE_PROJECT_ID to your .env file")

ee.Initialize(project=PROJECT_ID)

print("Earth Engine initialised successfully!")


# --------------------------------------------------
# 2. DEFINE STUDY AREA
# --------------------------------------------------

admin = (
    ee.FeatureCollection("FAO/GAUL/2015/level2")
    .filter(ee.Filter.eq("ADM0_NAME", "India"))
    .filter(ee.Filter.eq("ADM1_NAME", "Himachal Pradesh"))
)

# Account for possible spelling variations
aoi_fc = admin.filter(
    ee.Filter.inList("ADM2_NAME", ["Kullu", "Kulu"])
)

aoi_count = aoi_fc.size().getInfo()

if aoi_count == 0:
    available = admin.aggregate_array("ADM2_NAME").getInfo()
    raise ValueError(
        f"Kullu boundary not found. Available districts: {available}"
    )

aoi = aoi_fc.geometry()

print("Study area: Kullu, Himachal Pradesh")


# --------------------------------------------------
# 3. LOAD SENTINEL-2 DATA
# --------------------------------------------------

START_DATE = "2023-07-01"
END_DATE = "2023-10-01"

sentinel_collection = (
    ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
    .filterBounds(aoi)
    .filterDate(START_DATE, END_DATE)
)

image_count = sentinel_collection.size().getInfo()

print("Number of satellite scenes:", image_count)

if image_count == 0:
    raise ValueError("No Sentinel-2 images found for this period")


# --------------------------------------------------
# 4. CLOUD MASKING
# --------------------------------------------------


def mask_clouds(image):
    """
    Mask no-data, defective, cloud-shadow,
    unclassified, cloud and snow pixels.
    """
    scl = image.select("SCL")

    clear_mask = (
        scl.neq(0)      # No data
        .And(scl.neq(1))    # Saturated / defective
        .And(scl.neq(3))    # Cloud shadows
        .And(scl.neq(7))    # Unclassified / low probability
        .And(scl.neq(8))    # Medium probability clouds
        .And(scl.neq(9))    # High probability clouds
        .And(scl.neq(10))   # Cirrus
        .And(scl.neq(11))   # Snow / ice
    )

    return image.updateMask(clear_mask)


cloud_masked = sentinel_collection.map(mask_clouds)


# --------------------------------------------------
# 5. CREATE MEDIAN COMPOSITE
# --------------------------------------------------

composite = (
    cloud_masked
    .median()
    .clip(aoi)
)

print("Median composite generated!")


# --------------------------------------------------
# 6. EXPORT GEOTIFF FOR GEOSPATIAL ANALYSIS
# --------------------------------------------------

export_image = composite.select([
    "B2", "B3", "B4", "B8", "B11", "B12"
])

task = ee.batch.Export.image.toDrive(
    image=export_image,
    description="Kullu_Sentinel2_2023",
    folder="EarthEngine",
    fileNamePrefix="kullu_sentinel2_2023",
    region=aoi,
    scale=20,
    crs="EPSG:32643",
    maxPixels=1e13,
    fileFormat="GeoTIFF"
)

task.start()

print("GeoTIFF export task started!")
print("Task status:", task.status())



# --------------------------------------------------
# 6. VISUALISE TRUE COLOUR IMAGE
# --------------------------------------------------

visualisation = {
    "bands": ["B4", "B3", "B2"],
    "min": 0,
    "max": 3000,
    "gamma": 1.2
}

rgb_image = composite.visualize(**visualisation)


# --------------------------------------------------
# 7. SAVE OUTPUT
# --------------------------------------------------

output_dir = Path("outputs")
output_dir.mkdir(parents=True, exist_ok=True)

thumbnail_url = rgb_image.getThumbURL({
    "region": aoi,
    "dimensions": 1600,
    "format": "png"
})

response = requests.get(thumbnail_url, timeout=120)
response.raise_for_status()

image_path = output_dir / "kullu_sentinel2_rgb_2023.png"

image_path.write_bytes(response.content)

metadata = {
    "study_area": "Kullu, Himachal Pradesh, India",
    "dataset": "COPERNICUS/S2_SR_HARMONIZED",
    "start_date": START_DATE,
    "end_date": END_DATE,
    "number_of_scenes": image_count,
    "composite_method": "Median",
    "cloud_mask": "Sentinel-2 SCL"
}

with open(output_dir / "metadata.json", "w") as file:
    json.dump(metadata, file, indent=4)

print("Satellite image saved:", image_path)
print("Metadata saved!")
print("FIRST MILESTONE COMPLETED!")
