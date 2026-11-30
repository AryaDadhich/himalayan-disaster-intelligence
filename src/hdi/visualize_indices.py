
import rasterio
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

input_path = "data/processed/kullu_indices_2023.tif"
output_dir = Path("outputs")
output_dir.mkdir(exist_ok=True)

with rasterio.open(input_path) as src:
    ndvi = src.read(1)
    ndmi = src.read(2)

def save_map(data, title, filename, cmap, vmin=-1, vmax=1):
    plt.figure(figsize=(10, 8))
    plt.imshow(data, cmap=cmap, vmin=vmin, vmax=vmax)
    plt.colorbar(label=title)
    plt.title(title)
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(output_dir / filename, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Saved: {output_dir / filename}")

save_map(ndvi, "NDVI - Vegetation Index", "kullu_ndvi.png", "RdYlGn")
save_map(ndmi, "NDMI - Moisture Index", "kullu_ndmi.png", "BrBG")

print("Both index maps generated!")
