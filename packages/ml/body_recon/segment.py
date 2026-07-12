"""Background removal via rembg (U^2-Net, CPU-friendly)."""

import numpy as np
from PIL import Image
from rembg import remove


def segment_person(image: Image.Image) -> tuple[Image.Image, np.ndarray]:
    """Returns (rgba_cutout, binary_mask) where mask is (H, W) bool, True = person."""
    rgba = remove(image.convert("RGB"))
    mask = np.array(rgba.split()[-1]) > 127
    return rgba, mask
