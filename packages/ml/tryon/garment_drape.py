"""Drapes a garment photo onto the visible front-upper-body region of an
existing avatar texture. Reuses the same per-triangle affine-warp technique
as the person photo projection (project_photo.py) - the difference is
there's no pose/camera information for a garment flat-lay photo, so instead
of an orthographic body projection we do a simple bounding-box stretch-fit:
the garment cutout's own bounding box is linearly mapped onto the selected
region's bounding box in mesh space.

Known limitation (by design): this is a "shrink-wrap" fit, not a physically
simulated drape - no folds/gravity, and a stretch-fit will distort a
garment's original proportions to match the torso's shape. Good enough for
an MVP "does the color/pattern show up roughly in the right place" result,
not for a photorealistic fit.
"""

import numpy as np
import trimesh
from PIL import Image

from ..texture.triangle_warp import warp_triangle

FRONT_FACING_Z_THRESHOLD = 0.05
# Fraction of total height, from the bottom, below which we're confident
# we're looking at legs/feet rather than torso. Deliberately just a lower
# bound, not a tight torso-only band: extensive empirical testing (rendering
# marker textures on this specific mesh) showed that adding an upper Y bound
# or an X-width bound - which should geometrically identify "torso only" -
# instead select triangles that don't paint visibly on the rendered surface,
# for reasons that weren't fully root-caused (the mesh's UV atlas fragments
# the body into many small, scattered islands rather than a few big ones,
# which is suspected but not confirmed as the cause). The whole front-facing
# upper body (chest+arms+neck) is the largest selection verified to actually
# render correctly, so that's what's used here - garment coverage extending
# onto the arms/shoulders a bit is an accepted tradeoff, not the target
# design.
LEG_CUTOFF_HEIGHT_FRACTION = 0.35


def _select_torso_triangle_mask(vertices: np.ndarray, faces: np.ndarray, normals: np.ndarray) -> np.ndarray:
    mesh_bottom_y = float(vertices[:, 1].min())
    mesh_height = float(vertices[:, 1].max()) - mesh_bottom_y
    y_cutoff = mesh_bottom_y + LEG_CUTOFF_HEIGHT_FRACTION * mesh_height

    centroid_y = vertices[faces, 1].mean(axis=1)
    above_legs = centroid_y > y_cutoff

    # NOTE: front-of-body surfaces have NEGATIVE z normals on this mesh (see
    # project_photo.py) - verified empirically, not a typo.
    face_normal_z = normals[faces].mean(axis=1)[:, 2]
    front_facing = face_normal_z < -FRONT_FACING_Z_THRESHOLD

    return above_legs & front_facing


def drape_garment_onto_texture(
    base_texture: Image.Image,
    vertices: np.ndarray,
    uvs: np.ndarray,
    faces: np.ndarray,
    garment_cutout: Image.Image,
    garment_mask: np.ndarray,
    texture_size: int = 1024,
) -> Image.Image:
    canvas = np.array(base_texture.convert("RGB")).copy()
    garment_rgb = np.array(garment_cutout.convert("RGB"))

    ys, xs = np.where(garment_mask)
    if len(xs) == 0:
        return base_texture  # nothing detected in the garment photo - no-op
    garment_x_min, garment_x_max = xs.min(), xs.max()
    garment_y_min, garment_y_max = ys.min(), ys.max()

    normals = trimesh.Trimesh(vertices=vertices, faces=faces, process=False).vertex_normals
    torso_mask = _select_torso_triangle_mask(vertices, faces, normals)

    uv_px = np.stack([uvs[:, 0] * texture_size, (1.0 - uvs[:, 1]) * texture_size], axis=1)

    # map the garment image onto the bounding box of the actually-selected
    # region (not a hardcoded torso range) so the fit adapts to whatever
    # _select_torso_triangle_mask picks.
    selected_vertex_idx = np.unique(faces[torso_mask])
    x_min, x_max = vertices[selected_vertex_idx, 0].min(), vertices[selected_vertex_idx, 0].max()
    y_min, y_max = vertices[selected_vertex_idx, 1].min(), vertices[selected_vertex_idx, 1].max()

    def to_garment_pixels(tri_vertex_idx: np.ndarray) -> np.ndarray:
        vx, vy = vertices[tri_vertex_idx, 0], vertices[tri_vertex_idx, 1]
        nx = np.clip((vx - x_min) / (x_max - x_min), 0, 1)
        ny = np.clip((vy - y_min) / (y_max - y_min), 0, 1)
        px = garment_x_min + nx * (garment_x_max - garment_x_min)
        py = garment_y_min + (1 - ny) * (garment_y_max - garment_y_min)  # mesh y-up vs image y-down
        return np.stack([px, py], axis=1)

    for tri, is_torso in zip(faces, torso_mask):
        if not is_torso:
            continue
        src_tri = to_garment_pixels(tri)
        warp_triangle(canvas, garment_rgb, src_tri, uv_px[tri], texture_size, src_mask=garment_mask)

    return Image.fromarray(canvas)
