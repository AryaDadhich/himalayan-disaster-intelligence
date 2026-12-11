"""
Glacial lake area time series (Sentinel-2, Google Earth Engine).

Question this answers:
    How fast is a Himalayan glacial lake growing, year by year?

Default lake: Ghepang Ghat (Gepang Gath) glacial lake, Lahaul & Spiti, HP.
It is one of the high-risk GLOF lakes in Himachal and has published growth
estimates (ISRO, NRSC, IIT Mandi), so our numbers can be checked against them.

Method (deliberately simple and explainable):
    1. For each year, take Sentinel-2 L2A scenes from the late ablation season
       (default 15 Aug - 15 Oct), when the lake is ice-free and snow cover is lowest.
    2. Mask clouds, cloud shadows and defective pixels with the SCL band.
       (Snow is NOT masked here: we are measuring water, and masking snow
       would delete pixels around the lake edge.)
    3. Per-year median of MNDWI = (Green - SWIR1) / (Green + SWIR1).
    4. Water = MNDWI > threshold AND slope < MAX_SLOPE_DEG.
       The slope mask removes steep terrain shadows that can look like water.
    5. Vectorise the water mask and keep only the polygon containing the lake
       seed point, so other ponds and river pixels in the box are not counted.
    6. Area (hectares) = sum of pixel areas.

Outputs:
    outputs/lake_area_timeseries.csv
    outputs/lake_area_timeseries.png
    outputs/lake_masks/<year>.png   (thumbnail of the water mask per year)

Run from the repo root:
    python src/hdi/glacial_lake_timeseries.py
    python src/hdi/glacial_lake_timeseries.py --start-year 2017 --threshold 0.2

BEFORE TRUSTING THE NUMBERS: open the lake in the Earth Engine Code Editor
(or Copernicus Browser) and confirm LAKE_SEED sits on open water and BBOX
contains the whole lake with some margin. Then look at every mask PNG.
"""

import argparse
import csv
import os
from pathlib import Path

import ee
import requests
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

LAKE_NAME = "Ghepang Ghat (Gepang Gath) glacial lake"

# Approximate location. VERIFY on a map before relying on results.
# (lon, lat) of a point that is clearly on open lake water.
LAKE_SEED = (77.2212, 32.5253)

# Bounding box around the lake: [west, south, east, north].
BBOX = [77.19, 32.49, 77.27, 32.55]

SEASON_START = "08-15"   # MM-DD
SEASON_END = "10-15"     # MM-DD (exclusive)
MAX_SCENE_CLOUD = 60     # scene-level pre-filter only; SCL does pixel masking
MAX_SLOPE_DEG = 10       # lake surfaces are flat
SCALE = 10               # metres; B3 is 10 m, B11 (20 m) is resampled

OUTPUT_DIR = Path("outputs")
MASK_DIR = OUTPUT_DIR / "lake_masks"


# ---------------------------------------------------------------------------
# Earth Engine helpers
# ---------------------------------------------------------------------------

def init_ee():
    load_dotenv()
    project_id = os.getenv("EE_PROJECT_ID")
    if not project_id:
        raise ValueError("Add EE_PROJECT_ID to your .env file")
    ee.Initialize(project=project_id)


def mask_s2(image):
    """Keep pixels that are not clouds, shadows, cirrus, defective or no-data."""
    scl = image.select("SCL")
    bad = (
        scl.eq(0)        # no data
        .Or(scl.eq(1))   # saturated / defective
        .Or(scl.eq(3))   # cloud shadow
        .Or(scl.eq(8))   # cloud, medium probability
        .Or(scl.eq(9))   # cloud, high probability
        .Or(scl.eq(10))  # thin cirrus
    )
    return image.updateMask(bad.Not())


def add_mndwi(image):
    mndwi = image.normalizedDifference(["B3", "B11"]).rename("MNDWI")
    return image.addBands(mndwi)


def yearly_water(year, region, threshold, flat):
    start = f"{year}-{SEASON_START}"
    end = f"{year}-{SEASON_END}"

    collection = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(region)
        .filterDate(start, end)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", MAX_SCENE_CLOUD))
        .map(mask_s2)
        .map(add_mndwi)
    )

    n_scenes = collection.size()
    mndwi = collection.select("MNDWI").median().clip(region)

    # How many clear observations each pixel had (quality flag).
    clear_obs = collection.select("MNDWI").count().clip(region)

    water = mndwi.gt(threshold).And(flat).selfMask().rename("water")

    # Vectorise water and keep only the polygon that contains the seed point,
    # so other ponds and river pixels inside the box are not counted.
    seed = ee.Geometry.Point(LAKE_SEED)
    polygons = water.reduceToVectors(
        geometry=region,
        scale=SCALE,
        geometryType="polygon",
        eightConnected=False,
        maxPixels=1e9,
    )
    lake_fc = polygons.filterBounds(seed)
    found = lake_fc.size().gt(0)

    area_m2 = ee.Algorithms.If(found, lake_fc.geometry().area(maxError=1), 0)

    min_obs_on_lake = ee.Algorithms.If(
        found,
        clear_obs.reduceRegion(
            reducer=ee.Reducer.min(),
            geometry=lake_fc.geometry(),
            scale=SCALE,
            maxPixels=1e9,
        ).get("MNDWI"),
        None,
    )

    lake_image = ee.Image().byte().paint(lake_fc, 1).selfMask()

    return {
        "n_scenes": n_scenes,
        "area_m2": area_m2,
        "seed_on_water": found,
        "min_clear_obs_on_lake": min_obs_on_lake,
        "lake_image": lake_image,
        "mndwi": mndwi,
    }


def save_thumbnail(image, region, path):
    url = image.getThumbURL(
        {"region": region, "dimensions": 600, "format": "png"}
    )
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    path.write_bytes(response.content)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--start-year", type=int, default=2016)
    parser.add_argument("--end-year", type=int, default=2025)
    parser.add_argument("--threshold", type=float, default=0.1,
                        help="MNDWI threshold for water (try 0.0 to 0.3)")
    parser.add_argument("--no-thumbnails", action="store_true")
    args = parser.parse_args()

    init_ee()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    MASK_DIR.mkdir(parents=True, exist_ok=True)

    region = ee.Geometry.Rectangle(BBOX)
    slope = ee.Terrain.slope(ee.Image("USGS/SRTMGL1_003"))
    flat = slope.lt(MAX_SLOPE_DEG)

    rows = []
    for year in range(args.start_year, args.end_year + 1):
        result = yearly_water(year, region, args.threshold, flat)
        info = ee.Dictionary({
            "n_scenes": result["n_scenes"],
            "area_m2": result["area_m2"],
            "seed_on_water": result["seed_on_water"],
            "min_clear_obs_on_lake": result["min_clear_obs_on_lake"],
        }).getInfo()

        area_m2 = info.get("area_m2") or 0
        row = {
            "year": year,
            "area_ha": round(area_m2 / 10_000, 2),
            "n_scenes": info.get("n_scenes"),
            "seed_on_water": bool(info.get("seed_on_water")),
            "min_clear_obs_on_lake": info.get("min_clear_obs_on_lake"),
        }
        rows.append(row)
        print(row)

        if not args.no_thumbnails:
            vis = result["mndwi"].visualize(min=-0.5, max=0.5,
                                            palette=["8c510a", "f6e8c3", "01665e"])
            lake_vis = result["lake_image"].visualize(palette=["2166ac"])
            save_thumbnail(ee.ImageCollection([vis, lake_vis]).mosaic(),
                           region, MASK_DIR / f"{year}.png")

    csv_path = OUTPUT_DIR / "lake_area_timeseries.csv"
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print("Saved:", csv_path)

    plot_timeseries(rows, args.threshold)


def plot_timeseries(rows, threshold):
    import matplotlib.pyplot as plt
    import numpy as np

    good = [r for r in rows if r["seed_on_water"] and r["area_ha"] > 0]
    if len(good) < 2:
        print("Not enough valid years to plot. Check LAKE_SEED and BBOX.")
        return

    years = np.array([r["year"] for r in good])
    area = np.array([r["area_ha"] for r in good])
    slope, intercept = np.polyfit(years, area, 1)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(years, area, marker="o", color="#2166ac", label="Lake area")
    ax.plot(years, slope * years + intercept, linestyle="--", color="#888888",
            label=f"Linear trend: {slope:+.2f} ha/year")
    ax.set_xlabel("Year (late-season composite, Aug 15 - Oct 15)")
    ax.set_ylabel("Area (hectares)")
    ax.set_title(f"{LAKE_NAME}\nSentinel-2 MNDWI > {threshold}, slope < {MAX_SLOPE_DEG} deg")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()

    out = OUTPUT_DIR / "lake_area_timeseries.png"
    fig.savefig(out, dpi=200)
    print("Saved:", out)
    print(f"Trend: {slope:+.2f} ha/year over {years.min()}-{years.max()}")


if __name__ == "__main__":
    main()
