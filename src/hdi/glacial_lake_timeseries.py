"""
Glacial lake area time series (Sentinel-2, Google Earth Engine).

Question this answers:
    How fast is a Himalayan glacial lake growing, year by year?

Default lake: Ghepang Ghat (Gepang Gath) glacial lake, Lahaul & Spiti, HP.
ISRO, NRSC and IIT Mandi have published growth estimates for this lake,
so the numbers here can be checked against theirs.

Method:
    1. For each year, take Sentinel-2 L2A scenes from the late ablation season
       (default 15 Aug - 15 Oct), when the lake is ice-free and snow is lowest.
    2. Mask clouds, cloud shadows and defective pixels with the SCL band.
       Snow is NOT masked: we are measuring water, and masking snow would
       delete pixels at the lake edge.
    3. Per-year median of MNDWI = (Green - SWIR1) / (Green + SWIR1).
    4. Water = MNDWI > threshold (optionally also slope < max_slope).
    5. Vectorise the water mask and keep only the polygon that contains the
       lake seed point, so other ponds and river pixels are not counted.
    6. Area = polygon area. The polygon itself is saved, so outlines from
       different years can be overlaid on one map.

Why the slope filter is OFF by default:
    The first version kept only water on slopes under 10 degrees, using the
    SRTM DEM. SRTM was acquired in February 2000, when the area the lake has
    since grown into was still glacier ice. That ice surface and ice front
    are steep in the DEM, so the slope filter removed exactly the new lake
    area, and the trend came out flat (-0.12 ha/year). Run with
    --max-slope 10 to reproduce that, and --sensitivity to compare settings.
    Without the slope filter, the seed-point polygon step is what keeps
    terrain shadows out, so check the mask images for shadows attached to
    the lake.

Outputs (in outputs/):
    lake_area_timeseries.csv    one row per year, with quality flags
    lake_area_timeseries.png    area per year, with two trend estimates
    lake_outlines.geojson       the lake polygon for each year
    lake_growth_map.png         all years' outlines on one map
    lake_masks/<year>.png       true colour with that year's outline
    lake_sensitivity.csv/.png   only with --sensitivity

Run from the repo root:
    python src/hdi/glacial_lake_timeseries.py
    python src/hdi/glacial_lake_timeseries.py --threshold 0.2
    python src/hdi/glacial_lake_timeseries.py --max-slope 10   # old behaviour
    python src/hdi/glacial_lake_timeseries.py --sensitivity
"""

import argparse
import csv
import json
import math
import os
from pathlib import Path

import ee
import requests
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

LAKE_NAME = "Ghepang Ghat (Gepang Gath) glacial lake"

# (lon, lat) of a point on open water in every year, near the moraine-dam end.
# Checked in the Earth Engine Code Editor (scripts/check_lake_location.js).
LAKE_SEED = (77.2212, 32.5253)

# Bounding box around the lake: [west, south, east, north].
BBOX = [77.19, 32.49, 77.27, 32.55]

SEASON_START = "08-15"   # MM-DD
SEASON_END = "10-15"     # MM-DD (exclusive)
MAX_SCENE_CLOUD = 60     # scene-level pre-filter only; SCL does pixel masking
SCALE = 10               # metres; B3 is 10 m, B11 (20 m) is resampled

# A year is flagged as low quality, and left out of the trend, if it has
# fewer scenes than this, or if any lake pixel had fewer clear observations.
MIN_SCENES = 3
MIN_CLEAR_OBS = 2

SENSITIVITY_THRESHOLDS = [0.0, 0.1, 0.2]
SENSITIVITY_SLOPES = [None, 10]   # None = no slope filter

OUTPUT_DIR = Path("outputs")
MASK_DIR = OUTPUT_DIR / "lake_masks"


# ---------------------------------------------------------------------------
# Earth Engine
# ---------------------------------------------------------------------------

def init_ee():
    load_dotenv()
    project_id = os.getenv("EE_PROJECT_ID")
    if not project_id:
        raise ValueError("Add EE_PROJECT_ID to your .env file")
    ee.Initialize(project=project_id)


def mask_s2(image):
    """Remove clouds, cloud shadows, cirrus, defective and no-data pixels."""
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
    return image.addBands(image.normalizedDifference(["B3", "B11"]).rename("MNDWI"))


def season_collection(year, region):
    return (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(region)
        .filterDate(f"{year}-{SEASON_START}", f"{year}-{SEASON_END}")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", MAX_SCENE_CLOUD))
        .map(mask_s2)
        .map(add_mndwi)
    )


def lake_for_year(year, region, threshold, max_slope):
    """Build the (lazy) Earth Engine objects for one year's lake."""
    collection = season_collection(year, region)
    mndwi = collection.select("MNDWI").median().clip(region)
    clear_obs = collection.select("MNDWI").count().clip(region)

    water = mndwi.gt(threshold)
    if max_slope is not None:
        slope = ee.Terrain.slope(ee.Image("USGS/SRTMGL1_003"))
        water = water.And(slope.lt(max_slope))
    water = water.selfMask().rename("water")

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
    lake_geom = lake_fc.geometry()

    stats = ee.Dictionary({
        "n_scenes": collection.size(),
        "seed_on_water": found,
        "area_m2": ee.Algorithms.If(found, lake_geom.area(maxError=1), 0),
        "min_clear_obs_on_lake": ee.Algorithms.If(
            found,
            clear_obs.reduceRegion(
                reducer=ee.Reducer.min(), geometry=lake_geom,
                scale=SCALE, maxPixels=1e9,
            ).get("MNDWI"),
            None,
        ),
    })
    return {
        "stats": stats,
        "lake_fc": lake_fc,
        "found": found,
        "lake_geom": lake_geom,
        "rgb": collection.select(["B4", "B3", "B2"]).median().clip(region),
    }


def year_row(year, region, threshold, max_slope, want_outline=False):
    """Run one year on the server and return a plain dict (+ outline)."""
    lake = lake_for_year(year, region, threshold, max_slope)
    payload = {"stats": lake["stats"]}
    if want_outline:
        payload["geometry"] = ee.Algorithms.If(lake["found"], lake["lake_geom"], None)
    info = ee.Dictionary(payload).getInfo()
    s = info["stats"]

    n_scenes = s.get("n_scenes") or 0
    seed_ok = bool(s.get("seed_on_water"))
    min_obs = s.get("min_clear_obs_on_lake")
    reasons = []
    if n_scenes < MIN_SCENES:
        reasons.append(f"only {n_scenes} scenes")
    if not seed_ok:
        reasons.append("seed not on water")
    if min_obs is not None and min_obs < MIN_CLEAR_OBS:
        reasons.append(f"some lake pixels had {min_obs} clear obs")

    row = {
        "year": year,
        "area_ha": round((s.get("area_m2") or 0) / 10_000, 2),
        "n_scenes": n_scenes,
        "seed_on_water": seed_ok,
        "min_clear_obs_on_lake": min_obs,
        "use_in_trend": not reasons,
        "quality_note": "; ".join(reasons),
    }
    return row, info.get("geometry"), lake


def save_thumbnail(lake, region, path):
    rgb = lake["rgb"].visualize(min=0, max=3000, gamma=1.2)
    outline = ee.Image().byte().paint(lake["lake_fc"], 1, 2).visualize(palette=["00e5ff"])
    url = ee.ImageCollection([rgb, outline]).mosaic().getThumbURL(
        {"region": region, "dimensions": 700, "format": "png"}
    )
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    path.write_bytes(response.content)


# ---------------------------------------------------------------------------
# Trend estimates (plain Python, no Earth Engine)
# ---------------------------------------------------------------------------

def ols_slope(xs, ys):
    """Ordinary least-squares slope."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / sxx, my - (sxy / sxx) * mx


def theil_sen_slope(xs, ys):
    """Median of pairwise slopes. One bad year cannot drag it far."""
    slopes = sorted(
        (ys[j] - ys[i]) / (xs[j] - xs[i])
        for i in range(len(xs)) for j in range(i + 1, len(xs))
        if xs[j] != xs[i]
    )
    m = len(slopes)
    mid = slopes[m // 2] if m % 2 else (slopes[m // 2 - 1] + slopes[m // 2]) / 2
    intercept = sorted(y - mid * x for x, y in zip(xs, ys))[len(xs) // 2]
    return mid, intercept


def trends(rows):
    good = [r for r in rows if r["use_in_trend"]]
    if len(good) < 3:
        return None
    xs = [r["year"] for r in good]
    ys = [r["area_ha"] for r in good]
    ols, ols_b = ols_slope(xs, ys)
    ts, ts_b = theil_sen_slope(xs, ys)
    return {"ols": ols, "ols_b": ols_b, "theil_sen": ts, "ts_b": ts_b,
            "n_years": len(good), "first": min(xs), "last": max(xs)}


# ---------------------------------------------------------------------------
# Outputs
# ---------------------------------------------------------------------------

def write_csv(rows, path):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print("Saved:", path)


def write_geojson(outlines, path):
    features = [
        {"type": "Feature", "properties": {"year": year}, "geometry": geom}
        for year, geom in sorted(outlines.items()) if geom
    ]
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    print("Saved:", path)


def settings_label(threshold, max_slope):
    slope_txt = "no slope filter" if max_slope is None else f"slope < {max_slope}°"
    return f"MNDWI > {threshold}, {slope_txt}"


def plot_timeseries(rows, t, threshold, max_slope, path):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 5))
    used = [r for r in rows if r["use_in_trend"]]
    flagged = [r for r in rows if not r["use_in_trend"]]

    ax.plot([r["year"] for r in rows], [r["area_ha"] for r in rows],
            color="#2166ac", alpha=0.35, zorder=1)
    ax.scatter([r["year"] for r in used], [r["area_ha"] for r in used],
               color="#2166ac", zorder=3, label="Lake area")
    if flagged:
        ax.scatter([r["year"] for r in flagged], [r["area_ha"] for r in flagged],
                   facecolors="white", edgecolors="#2166ac", zorder=3,
                   label="Low-quality year (not in trend)")

    if t:
        xs = [t["first"], t["last"]]
        ax.plot(xs, [t["theil_sen"] * x + t["ts_b"] for x in xs], color="#b2182b",
                label=f"Theil–Sen trend: {t['theil_sen']:+.2f} ha/yr")
        ax.plot(xs, [t["ols"] * x + t["ols_b"] for x in xs], color="#888888",
                linestyle="--", label=f"Least-squares trend: {t['ols']:+.2f} ha/yr")

    ax.set_xlabel("Year (late-season composite, 15 Aug – 15 Oct)")
    ax.set_ylabel("Lake area (hectares)")
    ax.set_title(f"{LAKE_NAME}\nSentinel-2, {settings_label(threshold, max_slope)}",
                 fontsize=11)
    ax.grid(alpha=0.3)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print("Saved:", path)


def _exterior_rings(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"][0]]
    if geom["type"] == "MultiPolygon":
        return [poly[0] for poly in geom["coordinates"]]
    if geom["type"] == "GeometryCollection":
        return [ring for g in geom["geometries"] for ring in _exterior_rings(g)]
    return []


def plot_growth_map(outlines, rows, path):
    """Overlay each good year's lake outline, coloured from early to late.
    Low-quality years are left off, since a cloudy year's outline is not
    a real shoreline."""
    import matplotlib.pyplot as plt
    from matplotlib import cm, colors

    good_years = {r["year"] for r in rows if r["use_in_trend"]}
    years = sorted(y for y, g in outlines.items() if g and y in good_years)
    if not years:
        print("No outlines to map.")
        return

    norm = colors.Normalize(vmin=years[0], vmax=years[-1])
    cmap = plt.get_cmap("viridis")
    fig, ax = plt.subplots(figsize=(8, 7))

    for year in years:
        for ring in _exterior_rings(outlines[year]):
            lons = [p[0] for p in ring]
            lats = [p[1] for p in ring]
            ax.plot(lons, lats, color=cmap(norm(year)), linewidth=1.4)

    lat0 = LAKE_SEED[1]
    ax.set_aspect(1 / math.cos(math.radians(lat0)))
    ax.plot(*LAKE_SEED, marker="x", color="#b2182b", markersize=7, label="Seed point")
    sm = cm.ScalarMappable(norm=norm, cmap=cmap)
    fig.colorbar(sm, ax=ax, label="Year", shrink=0.8)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title(f"{LAKE_NAME}: shoreline by year\n(low-quality years not shown)", fontsize=11)
    ax.ticklabel_format(useOffset=False)
    ax.legend(frameon=False, loc="lower left")
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print("Saved:", path)


def plot_sensitivity(results, path):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 5))
    for res in results:
        rows = res["rows"]
        style = "-" if res["max_slope"] is None else "--"
        ax.plot([r["year"] for r in rows], [r["area_ha"] for r in rows],
                linestyle=style, marker="o", markersize=3,
                label=settings_label(res["threshold"], res["max_slope"]))
    ax.set_xlabel("Year")
    ax.set_ylabel("Lake area (hectares)")
    ax.set_title("How much do the settings change the answer?", fontsize=11)
    ax.grid(alpha=0.3)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print("Saved:", path)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run_main(args, region):
    MASK_DIR.mkdir(parents=True, exist_ok=True)
    rows, outlines = [], {}
    for year in range(args.start_year, args.end_year + 1):
        row, geom, lake = year_row(year, region, args.threshold, args.max_slope,
                                   want_outline=True)
        rows.append(row)
        outlines[year] = geom
        print(row)
        if not args.no_thumbnails:
            save_thumbnail(lake, region, MASK_DIR / f"{year}.png")

    write_csv(rows, OUTPUT_DIR / "lake_area_timeseries.csv")
    write_geojson(outlines, OUTPUT_DIR / "lake_outlines.geojson")

    t = trends(rows)
    plot_timeseries(rows, t, args.threshold, args.max_slope,
                    OUTPUT_DIR / "lake_area_timeseries.png")
    plot_growth_map(outlines, rows, OUTPUT_DIR / "lake_growth_map.png")

    if t:
        print(f"\nTrend over {t['first']}-{t['last']} ({t['n_years']} good years):")
        print(f"  Theil-Sen:     {t['theil_sen']:+.2f} ha/year")
        print(f"  Least-squares: {t['ols']:+.2f} ha/year")
    else:
        print("\nFewer than 3 good years; no trend. Check LAKE_SEED, BBOX, masks.")


def run_sensitivity(args, region):
    results, summary = [], []
    for max_slope in SENSITIVITY_SLOPES:
        for threshold in SENSITIVITY_THRESHOLDS:
            label = settings_label(threshold, max_slope)
            print(f"\n--- {label} ---")
            rows = []
            for year in range(args.start_year, args.end_year + 1):
                row, _, _ = year_row(year, region, threshold, max_slope)
                rows.append(row)
                print(year, row["area_ha"], "ha", row["quality_note"])
            t = trends(rows)
            results.append({"threshold": threshold, "max_slope": max_slope, "rows": rows})
            summary.append({
                "threshold": threshold,
                "max_slope_deg": "none" if max_slope is None else max_slope,
                "theil_sen_ha_per_yr": round(t["theil_sen"], 2) if t else "",
                "least_squares_ha_per_yr": round(t["ols"], 2) if t else "",
                "good_years": t["n_years"] if t else 0,
                f"area_{args.start_year}_ha": rows[0]["area_ha"],
                f"area_{args.end_year}_ha": rows[-1]["area_ha"],
            })

    write_csv(summary, OUTPUT_DIR / "lake_sensitivity.csv")
    plot_sensitivity(results, OUTPUT_DIR / "lake_sensitivity.png")
    print()
    for s in summary:
        print(s)


def main():
    parser = argparse.ArgumentParser(description="Glacial lake area time series.")
    parser.add_argument("--start-year", type=int, default=2016)
    parser.add_argument("--end-year", type=int, default=2025)
    parser.add_argument("--threshold", type=float, default=0.1,
                        help="MNDWI threshold for water (default 0.1)")
    parser.add_argument("--max-slope", type=float, default=None,
                        help="Only count water on slopes below this many degrees "
                             "(SRTM, year 2000). Off by default; see docstring.")
    parser.add_argument("--sensitivity", action="store_true",
                        help="Compare thresholds and slope settings instead.")
    parser.add_argument("--no-thumbnails", action="store_true")
    args = parser.parse_args()

    init_ee()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    region = ee.Geometry.Rectangle(BBOX)

    if args.sensitivity:
        run_sensitivity(args, region)
    else:
        run_main(args, region)


if __name__ == "__main__":
    main()
