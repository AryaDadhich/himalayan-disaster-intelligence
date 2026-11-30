
import rasterio
import numpy as np
from pathlib import Path

raster_path = Path("data/raw/kullu_sentinel2_2023.tif")

band_names = {
    1: "Blue (B2)",
    2: "Green (B3)",
    3: "Red (B4)",
    4: "Near Infrared (B8)",
    5: "SWIR 1 (B11)",
    6: "SWIR 2 (B12)"
}

with rasterio.open(raster_path) as src:

    total_pixels = src.width * src.height

    print("\n--- RASTER QUALITY CHECK ---")
    print("Dimensions:", src.width, "x", src.height)
    print("CRS:", src.crs)
    print("Resolution:", src.res)

    for band_number in range(1, src.count + 1):

        data = src.read(band_number)

        finite_mask = np.isfinite(data)
        finite_values = data[finite_mask]

        nan_count = np.isnan(data).sum()
        infinite_count = np.isinf(data).sum()
        valid_count = finite_mask.sum()

        print(f"\n--- {band_names[band_number]} ---")

        print("Valid pixels:", valid_count)
        print("NaN pixels:", nan_count)
        print("Infinite pixels:", infinite_count)

        print(
            "Valid pixel percentage:",
            round(valid_count / total_pixels * 100, 2), "%"
        )

        if valid_count > 0:
            print("Minimum:", finite_values.min())
            print("Maximum:", finite_values.max())
            print("Mean:", round(float(finite_values.mean()), 2))
            print("2nd percentile:", np.percentile(finite_values, 2))
            print("98th percentile:", np.percentile(finite_values, 98))

print("\nQuality check completed!")
