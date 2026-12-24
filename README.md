# Himalayan Disaster Intelligence

On a mountain trek, I watched small streams swell into rivers that wiped out every route back, and our team had to be rescued by the Indian Army. I saw how little warning the people living there got, and I've wanted to work on that problem ever since. This project is my attempt to do that with satellite data.

<p align="left">
  <img src="assets/image.jpeg" alt="Flooded trail after the nalas overflowed" width="250">
</p>

**Current question: how fast are Himachal Pradesh's glacial lakes growing, and which ones should we be most worried about?**

When a glacial lake grows behind a weak moraine dam, it can burst and send a flood down the valley. This is called a glacial lake outburst flood (GLOF). South Lhonak in Sikkim did exactly this in October 2023. Tracking how lake area changes over time is one of the simplest early signals of risk, and Sentinel-2 imagery lets anyone measure it for free.

## Where it stands

| Step | Status |
|---|---|
| Earth Engine + Python setup | Done |
| Kullu exploration (true/false colour, NDVI, NDMI) | Done |
| Ghepang Ghat lake area, 2016–2025: first run | Done, but the result was wrong (see below) |
| Find out why, fix it, test how much the settings matter | Code done, re-run pending |
| Check my growth rate against ISRO's published estimate | Next |
| Same method on 9 fast-growing HP lakes (IIT Mandi list) | Planned |
| Plain-language risk bulletin in Hindi | Planned |

<!-- Add these once the re-run is done and you've checked every mask:
![Ghepang Ghat lake area](outputs/lake_area_timeseries.png)
![Ghepang Ghat shoreline by year](outputs/lake_growth_map.png) -->

## How the lake measurement works

I'm starting with **Ghepang Ghat (Gepang Gath) lake** above Sissu in Lahaul & Spiti. It's one of the largest glacial lakes in the western Indian Himalaya, and ISRO, NRSC and IIT Mandi have all studied it, so I can check my numbers against theirs.

For each year from 2016 to 2025:

1. Take every Sentinel-2 scene from **15 Aug to 15 Oct**. That's late summer, when the lake is ice-free and snow cover is lowest.
2. Remove clouds, cloud shadows and bad pixels using Sentinel-2's own scene classification band (SCL).
3. Calculate **MNDWI** (green vs. shortwave infrared), which makes water stand out.
4. Count a pixel as water if MNDWI is above a threshold (0.1 by default).
5. Keep only the water body that contains a point I placed on the lake, near the moraine-dam end so it's on water in every year. This keeps out nearby ponds, river pixels and most mountain shadows.
6. Add up the area, and save the lake outline so every year's shoreline can go on one map.
7. Flag years with fewer than 3 usable scenes, or where part of the lake had fewer than 2 clear looks, and leave them out of the trend.
8. Fit two trend lines: ordinary least squares, and Theil–Sen (the median of all year-to-year slopes), which one cloudy year can't drag around.

I deliberately haven't used machine learning yet. I want a baseline I can explain line by line before I add anything fancier.

### My first result was wrong, and why

The first run said the lake was **shrinking by 0.12 ha a year**. Published studies say it's clearly growing, so I went looking for the problem in my method rather than reporting the number.

The cause was a slope filter. To keep mountain shadows from being counted as water, I only counted water on ground flatter than 10°, using the SRTM elevation model. But SRTM was measured in **February 2000**. Back then, the area the lake has since grown into was still glacier ice, and the ice surface and ice front show up as steep slopes. So the filter threw away exactly the new part of the lake, measured only the old part, and got a flat line.

The filter is now off by default. The seed-point step (keep only the water body touching my point on the lake) does most of the shadow-blocking instead, and I check each year's outline by eye. `--max-slope 10` brings back the old behaviour, and `--sensitivity` runs both, at three water thresholds, so the effect is visible side by side.

```bash
python src/hdi/glacial_lake_timeseries.py                  # main run
python src/hdi/glacial_lake_timeseries.py --threshold 0.2  # stricter water threshold
python src/hdi/glacial_lake_timeseries.py --max-slope 10   # the old, broken behaviour
python src/hdi/glacial_lake_timeseries.py --sensitivity    # compare all settings
```

Outputs, all in `outputs/`:

| File | What it is |
|---|---|
| `lake_area_timeseries.csv` | Area per year, scene count, quality flag |
| `lake_area_timeseries.png` | Area per year with both trend lines |
| `lake_growth_map.png` | Every good year's shoreline on one map |
| `lake_outlines.geojson` | The outlines themselves (opens in QGIS or geojson.io) |
| `lake_masks/<year>.png` | True colour with that year's outline, for checking by eye |
| `lake_sensitivity.csv` / `.png` | Trend under each setting (with `--sensitivity`) |

`scripts/check_lake_location.js` shows the seed point and search box in the Earth Engine Code Editor.

## Earlier work: Kullu exploration

Before picking a specific question, I spent time learning Sentinel-2 on Kullu district: a July–September 2023 median composite with cloud masking, exported at 20 m, plus NDVI and NDMI maps.

![Kullu true and false colour](outputs/kullu_satellite_visualization.png)

**Something I got wrong at first:** my raster check said only about 48% of pixels were valid, and I assumed the export was broken. It wasn't. There were two causes:

- **The export is a rectangle, but Kullu isn't.** Everything inside the rectangle but outside the district boundary is blank after clipping. That alone accounts for a big share of the "missing" pixels.
- **My cloud mask also removed snow and ice (SCL class 11).** In a Himalayan district, that wipes out most of the high-altitude terrain. That's fine for a vegetation index, but completely wrong if you care about glaciers. It's why the lake script doesn't mask snow.

The real lesson: the right percentage to check is valid pixels *inside the boundary*, not inside the rectangle.

## Running it yourself

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file with your Earth Engine project ID:

```
EE_PROJECT_ID=your-project-id
```

Then authenticate once with `python scripts/authenticate_gee.py`.

| Script | What it does |
|---|---|
| `src/hdi/glacial_lake_timeseries.py` | Lake area per year, trend, shoreline map |
| `scripts/check_lake_location.js` | Code Editor check of the seed point and box |
| `scripts/fetch_sentinel2.py` | Kullu composite export to Google Drive |
| `src/hdi/inspect_raster.py` | Valid-pixel and value checks on the export |
| `src/hdi/create_indices.py` | NDVI and NDMI from the export |
| `src/hdi/visualize_raster.py`, `visualize_indices.py` | Maps |

The large GeoTIFFs aren't committed (GitHub's 100 MB limit). Running `fetch_sentinel2.py` and downloading the export from Drive into `data/raw/` recreates them.

```
data/raw/          exported Sentinel-2 GeoTIFFs (not committed)
data/processed/    derived rasters (not committed)
outputs/           charts, maps, CSVs, metadata
scripts/           setup and data export
src/hdi/           analysis code
reports/           daily log
```

## Limitations

- Lake area is only one signal of risk. A real GLOF assessment also looks at dam stability, lake depth, the slopes above the lake and who lives downstream.
- A single MNDWI threshold can be off at the lake edge, especially with floating ice, silty meltwater or shadow. The `--sensitivity` run shows how much this moves the trend.
- With the slope filter off, a shadow touching the shoreline could get counted as lake. That's why every year's outline gets checked by eye.
- SRTM (2000) is older than most of the lake's growth, so any terrain-based step near the glacier needs care.
- None of this is an official warning. It's an independent analysis that I'll validate against published studies.

## Sources I'm checking against

- ISRO, *Satellite Insights: Expanding Glacial Lakes in the Indian Himalayas*
- NRSC, *Ghepang Ghat Glacial Lake GLOF Risk Assessment Report* (Nov 2023)
- IIT Mandi study on nine rapidly expanding glacial lakes in Himachal Pradesh
- Central Water Commission, *Comprehensive Trend Analysis Report of Glacial Lakes (2011–2023)*

---

Daily progress notes are in [`reports/daily_log.md`](reports/daily_log.md). Feedback is welcome, especially from anyone who works on GLOFs or with hyperspectral data.
