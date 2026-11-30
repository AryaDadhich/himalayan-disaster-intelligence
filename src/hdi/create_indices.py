
import rasterio
import numpy as np
from pathlib import Path

input_path = Path("data/raw/kullu_sentinel2_2023.tif")
output_path = Path("data/processed/kullu_indices_2023.tif")

output_path.parent.mkdir(parents=True, exist_ok=True)

with rasterio.open(input_path) as src:
    # Band order: B2, B3, B4, B8, B11, B12
    red = src.read(3).astype("float32")
    nir = src.read(4).astype("float32")
    swir1 = src.read(5).astype("float32")

    # Calculate NDVI
    ndvi_denominator = nir + red
    ndvi = np.full(red.shape, np.nan, dtype="float32")
    np.divide(
        nir - red,
        ndvi_denominator,
        out=ndvi,
        where=np.isfinite(ndvi_denominator) & (ndvi_denominator != 0)
    )

    # Calculate NDMI
    ndmi_denominator = nir + swir1
    ndmi = np.full(red.shape, np.nan, dtype="float32")
    np.divide(
        nir - swir1,
        ndmi_denominator,
        out=ndmi,
        where=np.isfinite(ndmi_denominator) & (ndmi_denominator != 0)
    )

    profile = src.profile.copy()
    profile.update(
        count=2,
        dtype="float32",
        nodata=np.nan,
        compress="lzw"
    )

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(ndvi, 1)
        dst.write(ndmi, 2)
        dst.set_band_description(1, "NDVI")
        dst.set_band_description(2, "NDMI")

    print("NDVI range:", np.nanmin(ndvi), np.nanmax(ndvi))
    print("NDMI range:", np.nanmin(ndmi), np.nanmax(ndmi))

print("Indices saved:", output_path)
