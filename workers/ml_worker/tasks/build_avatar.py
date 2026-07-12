import io

import numpy as np
from PIL import Image

from ml.body_recon.landmarks import detect_pose
from ml.body_recon.makehuman_fit import fit_body_mesh
from ml.body_recon.segment import segment_person
from ml.texture.bake_glb import export_glb
from ml.texture.mesh_io import save_mesh_npz
from ml.texture.project_photo import project_photo_to_texture

import storage


def run_build_avatar(payload: dict) -> dict:
    photo_key = payload["photo_key"]
    height_cm = float(payload["height_cm"])
    gender_score = float(payload["gender_score"])

    photo_bytes = storage.read_bytes(photo_key)
    photo = Image.open(io.BytesIO(photo_bytes)).convert("RGB")

    pose_result = detect_pose(np.array(photo))  # raises FramingError on bad photos
    cutout_rgba, mask = segment_person(photo)

    vertices, uvs, faces = fit_body_mesh(gender_score=gender_score, height_cm=height_cm)
    texture = project_photo_to_texture(vertices, uvs, faces, cutout_rgba, mask, pose_result)
    glb_bytes = export_glb(vertices, uvs, faces, texture)

    # mesh + base texture are persisted (not just the final GLB) so a later
    # apply_garment job can re-texture this exact avatar without redoing
    # body-fitting/pose-detection from scratch.
    mesh_key = storage.save_bytes(save_mesh_npz(vertices, uvs, faces), prefix="avatars/mesh", ext="npz")
    texture_buffer = io.BytesIO()
    texture.save(texture_buffer, format="PNG")
    texture_key = storage.save_bytes(texture_buffer.getvalue(), prefix="avatars/texture", ext="png")
    glb_key = storage.save_bytes(glb_bytes, prefix="avatars", ext="glb")

    return {"glb_key": glb_key, "mesh_key": mesh_key, "texture_key": texture_key}
