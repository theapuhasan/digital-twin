"""Background removal for a garment photo (flat-lay/hanger/screenshot).
Same rembg technique as person segmentation, just named for its own use
site since the input isn't a person."""

import numpy as np
from PIL import Image
from rembg import remove


def segment_garment(image: Image.Image) -> tuple[Image.Image, np.ndarray]:
    rgba = remove(image.convert("RGB"))
    mask = np.array(rgba.split()[-1]) > 127
    return rgba, mask
