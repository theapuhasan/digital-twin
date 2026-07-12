"""Shared per-triangle affine-warp helper: paints one triangle's worth of a
source image into a destination canvas at given destination coordinates
(usually UV-space pixel coordinates). Used by both the person-photo
projection (project_photo.py) and garment draping (tryon/garment_drape.py) -
the "warp a flat image onto a mesh's texture, one triangle at a time"
technique is identical in both, only how src/dst triangle coordinates are
computed differs.
"""

import cv2
import numpy as np


def warp_triangle(
    canvas: np.ndarray,
    src_image: np.ndarray,
    src_tri: np.ndarray,
    dst_tri: np.ndarray,
    canvas_size: int,
    src_mask: np.ndarray | None = None,
    min_mask_coverage: float = 0.5,
) -> bool:
    """Warps the triangular region `src_tri` of `src_image` into `canvas` at
    `dst_tri`. Returns False (leaving canvas untouched) if the source is out
    of bounds, degenerate, or (when src_mask is given) mostly background at
    that location - callers treat False as "leave whatever was already
    there" rather than an error."""
    src_h, src_w = src_image.shape[:2]

    src_tri = src_tri.astype(np.float32)
    dst_tri = dst_tri.astype(np.float32)

    src_x_min, src_y_min = np.floor(src_tri.min(axis=0)).astype(int)
    src_x_max, src_y_max = np.ceil(src_tri.max(axis=0)).astype(int)
    if src_x_min < 0 or src_y_min < 0 or src_x_max > src_w or src_y_max > src_h:
        return False
    if src_x_max <= src_x_min or src_y_max <= src_y_min:
        return False

    if src_mask is not None:
        crop_mask = src_mask[src_y_min:src_y_max, src_x_min:src_x_max]
        if crop_mask.size == 0 or crop_mask.mean() < min_mask_coverage:
            return False

    dst_x_min, dst_y_min = np.floor(dst_tri.min(axis=0)).astype(int)
    dst_x_max, dst_y_max = np.ceil(dst_tri.max(axis=0)).astype(int)
    dst_x_min, dst_y_min = max(dst_x_min, 0), max(dst_y_min, 0)
    dst_x_max, dst_y_max = min(dst_x_max, canvas_size), min(dst_y_max, canvas_size)
    if dst_x_max <= dst_x_min or dst_y_max <= dst_y_min:
        return False

    # cv2.getAffineTransform requires float32 exactly - subtracting an int64
    # offset silently upcasts to float64, so cast back explicitly.
    src_tri_local = (src_tri - [src_x_min, src_y_min]).astype(np.float32)
    dst_tri_local = (dst_tri - [dst_x_min, dst_y_min]).astype(np.float32)

    warp_mat = cv2.getAffineTransform(src_tri_local, dst_tri_local)
    src_crop = src_image[src_y_min:src_y_max, src_x_min:src_x_max]
    dst_w, dst_h = dst_x_max - dst_x_min, dst_y_max - dst_y_min
    warped = cv2.warpAffine(src_crop, warp_mat, (dst_w, dst_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    tri_mask = np.zeros((dst_h, dst_w), dtype=np.uint8)
    cv2.fillConvexPoly(tri_mask, np.round(dst_tri_local).astype(np.int32), 1)

    region = canvas[dst_y_min:dst_y_max, dst_x_min:dst_x_max]
    region[tri_mask.astype(bool)] = warped[tri_mask.astype(bool)]
    return True


def fill_triangle(canvas: np.ndarray, dst_tri: np.ndarray, color: tuple[int, int, int], canvas_size: int) -> None:
    """Flat-fills a triangle (no source image involved) - used for the
    head/face flat skin-tone fill."""
    x_min, y_min = np.floor(dst_tri.min(axis=0)).astype(int)
    x_max, y_max = np.ceil(dst_tri.max(axis=0)).astype(int)
    x_min, y_min = max(x_min, 0), max(y_min, 0)
    x_max, y_max = min(x_max, canvas_size), min(y_max, canvas_size)
    if x_max <= x_min or y_max <= y_min:
        return
    local_tri = np.round(dst_tri - [x_min, y_min]).astype(np.int32)
    tri_mask = np.zeros((y_max - y_min, x_max - x_min), dtype=np.uint8)
    cv2.fillConvexPoly(tri_mask, local_tri, 1)
    canvas[y_min:y_max, x_min:x_max][tri_mask.astype(bool)] = color
