import io

from PIL import Image

from ml.texture.bake_glb import export_glb
from ml.texture.mesh_io import load_mesh_npz
from ml.tryon.garment_drape import drape_garment_onto_texture
from ml.tryon.garment_segment import segment_garment

import storage
from db import SessionLocal
from models import Job


def run_apply_garment(payload: dict) -> dict:
    avatar_job_id = payload["avatar_job_id"]
    garment_photo_key = payload["garment_photo_key"]

    db = SessionLocal()
    try:
        avatar_job = db.get(Job, avatar_job_id)
        if avatar_job is None or avatar_job.status != "done":
            raise ValueError(f"avatar job {avatar_job_id} isn't a completed avatar")
        mesh_key = avatar_job.result["mesh_key"]
        texture_key = avatar_job.result["texture_key"]
    finally:
        db.close()

    vertices, uvs, faces = load_mesh_npz(storage.read_bytes(mesh_key))
    base_texture = Image.open(io.BytesIO(storage.read_bytes(texture_key))).convert("RGB")

    garment_photo = Image.open(io.BytesIO(storage.read_bytes(garment_photo_key))).convert("RGB")
    garment_cutout, garment_mask = segment_garment(garment_photo)

    new_texture = drape_garment_onto_texture(base_texture, vertices, uvs, faces, garment_cutout, garment_mask)
    glb_bytes = export_glb(vertices, uvs, faces, new_texture)

    texture_buffer = io.BytesIO()
    new_texture.save(texture_buffer, format="PNG")
    new_texture_key = storage.save_bytes(texture_buffer.getvalue(), prefix="avatars/texture", ext="png")
    glb_key = storage.save_bytes(glb_bytes, prefix="avatars", ext="glb")

    return {"glb_key": glb_key, "mesh_key": mesh_key, "texture_key": new_texture_key}
