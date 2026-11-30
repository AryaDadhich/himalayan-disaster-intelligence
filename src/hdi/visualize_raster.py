
import rasterio
import numpy as np
import matplotlib.pyplot as plt

raster_path = "data/raw/kullu_sentinel2_2023.tif"

with rasterio.open(raster_path) as src:

    # Read bands
    blue = src.read(1)
    green = src.read(2)
    red = src.read(3)
    nir = src.read(4)

    def stretch(band):
        valid = band[np.isfinite(band)]

        low, high = np.percentile(valid, [2, 98])

        result = (band - low) / (high - low)
        result = np.clip(result, 0, 1)

        return result

    # True colour: Red, Green, Blue
    rgb = np.dstack([
        stretch(red),
        stretch(green),
        stretch(blue)
    ])

    # False colour: NIR, Red, Green
    false_colour = np.dstack([
        stretch(nir),
        stretch(red),
        stretch(green)
    ])

    fig, axes = plt.subplots(1, 2, figsize=(16, 9))

    axes[0].imshow(rgb)
    axes[0].set_title("True Colour (B4, B3, B2)")
    axes[0].axis("off")

    axes[1].imshow(false_colour)
    axes[1].set_title("False Colour (B8, B4, B3)")
    axes[1].axis("off")

    plt.tight_layout()
    plt.savefig(
        "outputs/kullu_satellite_visualization.png",
        dpi=200,
        bbox_inches="tight"
    )

    plt.show()

print("Visualisation saved!")
