"""Projects a front-facing photo onto a mesh's UV texture.

Approach: orthographic front projection (align the photo's head-to-ankle
pixel span with the mesh's real-world height), then for each front-facing
triangle, affine-warp the corresponding photo region into that triangle's
UV location in the output texture (the standard "face-swap" warping
technique, applied per mesh triangle instead of per facial landmark).

Known limitation (by design, see plan): back/side triangles - and any front
triangle whose projected position falls outside the photo or the person
mask - are filled with a flat fallback tone sampled from the photo, since a
single front photo has no information about unseen geometry.
"""

import cv2
import numpy as np
import trimesh
from PIL import Image

from ..body_recon.landmarks import LEFT_ANKLE, LEFT_HIP, RIGHT_ANKLE, RIGHT_HIP, PoseResult, estimate_pixel_height
from .triangle_warp import fill_triangle, warp_triangle

FRONT_FACING_Z_THRESHOLD = 0.05
# NOTE: this MakeHuman-derived mesh faces the camera in the -Z direction
# (i.e. front-of-body surfaces have NEGATIVE z normals), the opposite of
# what you'd naively guess - verified empirically by rendering a marker
# texture on candidate triangles. Do not "simplify" this back to `> 0`.

# The face is a curved, high-detail surface where this technique's flat
# per-triangle warp reads as badly "wrong" (misaligned eyes/nose read as
# uncanny/alien far more than an approximate-colored patch would) - so the
# head is deliberately never photo-textured, just filled with a skin-tone
# flat color. Expressed as a fraction of total mesh height from the top.
HEAD_HEIGHT_FRACTION = 0.16

# Guards against MakeHuman's UV-seam triangles: at a seam, a triangle's 3
# vertices can have UVs that "wrap around" (e.g. u near 0 for one vertex,
# near 1 for another) even though they're adjacent in 3D - producing a huge
# fake destination triangle that stretches a small photo patch into a long
# streak. Skip any triangle whose UV-space edge is implausibly long.
UV_SEAM_MAX_EDGE_FRACTION = 0.3


def _compute_projection_params(vertices: np.ndarray, pose_result: PoseResult) -> tuple[float, float, float, float]:
    """Returns (scale_px_per_unit, anchor_px_x, anchor_px_y, mesh_center_x)."""
    pixel_height = estimate_pixel_height(pose_result)
    mesh_height = float(vertices[:, 1].max() - vertices[:, 1].min())
    scale = pixel_height / mesh_height

    l_hip_x, _ = pose_result.px(LEFT_HIP)
    r_hip_x, _ = pose_result.px(RIGHT_HIP)
    anchor_px_x = (l_hip_x + r_hip_x) / 2

    _, l_ankle_y = pose_result.px(LEFT_ANKLE)
    _, r_ankle_y = pose_result.px(RIGHT_ANKLE)
    anchor_px_y = max(l_ankle_y, r_ankle_y)

    mesh_center_x = float((vertices[:, 0].max() + vertices[:, 0].min()) / 2)
    return scale, anchor_px_x, anchor_px_y, mesh_center_x


def _project_vertices_to_pixels(vertices: np.ndarray, pose_result: PoseResult) -> np.ndarray:
    scale, anchor_px_x, anchor_px_y, mesh_center_x = _compute_projection_params(vertices, pose_result)
    mesh_bottom_y = float(vertices[:, 1].min())

    px_x = anchor_px_x + (vertices[:, 0] - mesh_center_x) * scale
    px_y = anchor_px_y - (vertices[:, 1] - mesh_bottom_y) * scale
    return np.stack([px_x, px_y], axis=1)


def _fallback_color(cutout_rgb: np.ndarray, mask: np.ndarray) -> tuple[int, int, int]:
    pixels = cutout_rgb[mask]
    if len(pixels) == 0:
        return (180, 150, 130)
    return tuple(int(c) for c in pixels.mean(axis=0))


def _skin_tone_color(cutout_rgb: np.ndarray, mask: np.ndarray) -> tuple[int, int, int]:
    """Classic YCrCb-range skin-color heuristic, used to color the head/face
    (which we deliberately never photo-texture) with something closer to the
    person's actual skin tone than the general fallback (which is dragged
    toward clothing color, being an average over the whole masked photo)."""
    ycrcb = cv2.cvtColor(cutout_rgb, cv2.COLOR_RGB2YCrCb)
    cr, cb = ycrcb[..., 1], ycrcb[..., 2]
    skin_mask = mask & (cr > 135) & (cr < 180) & (cb > 85) & (cb < 135)
    pixels = cutout_rgb[skin_mask]
    if len(pixels) < 50:
        return _fallback_color(cutout_rgb, mask)
    return tuple(int(c) for c in pixels.mean(axis=0))


def project_photo_to_texture(
    vertices: np.ndarray,
    uvs: np.ndarray,
    faces: np.ndarray,
    cutout_rgba: Image.Image,
    mask: np.ndarray,
    pose_result: PoseResult,
    texture_size: int = 1024,
) -> Image.Image:
    cutout_rgb = np.array(cutout_rgba.convert("RGB"))

    fallback = _fallback_color(cutout_rgb, mask)
    skin_tone = _skin_tone_color(cutout_rgb, mask)
    canvas = np.zeros((texture_size, texture_size, 3), dtype=np.uint8)
    canvas[:] = fallback

    normals = trimesh.Trimesh(vertices=vertices, faces=faces, process=False).vertex_normals
    projected_px = _project_vertices_to_pixels(vertices, pose_result)

    uv_px = np.stack([uvs[:, 0] * texture_size, (1.0 - uvs[:, 1]) * texture_size], axis=1)

    mesh_top_y = float(vertices[:, 1].max())
    mesh_height = mesh_top_y - float(vertices[:, 1].min())
    head_cutoff_y = mesh_top_y - HEAD_HEIGHT_FRACTION * mesh_height
    max_uv_edge = UV_SEAM_MAX_EDGE_FRACTION * texture_size

    for tri in faces:
        if vertices[tri, 1].max() > head_cutoff_y:
            # any vertex touching the head zone -> flatten the whole triangle,
            # so boundary triangles can't leak background/photo noise in
            fill_triangle(canvas, uv_px[tri], skin_tone, texture_size)
            continue  # head/face - always flat skin tone, never photo-textured

        face_normal_z = normals[tri].mean(axis=0)[2]
        if face_normal_z >= -FRONT_FACING_Z_THRESHOLD:
            continue  # back/side triangle - leave as fallback color

        dst_tri = uv_px[tri]
        dst_edges = np.linalg.norm(dst_tri - np.roll(dst_tri, 1, axis=0), axis=1)
        if dst_edges.max() > max_uv_edge:
            continue  # degenerate UV-seam triangle - leave as fallback

        warp_triangle(canvas, cutout_rgb, projected_px[tri], dst_tri, texture_size, src_mask=mask)

    return Image.fromarray(canvas)
