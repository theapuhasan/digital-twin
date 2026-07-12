import io

import numpy as np
import trimesh
from PIL import Image


def export_glb(vertices: np.ndarray, uvs: np.ndarray, faces: np.ndarray, texture: Image.Image | None = None) -> bytes:
    """Builds a GLB from raw arrays. `texture` is an RGB PIL image matching
    the mesh's UV layout; if omitted, a flat neutral-gray material is used
    (useful for Phase 1 geometry-only smoke tests before texturing exists)."""
    if texture is None:
        texture = Image.new("RGB", (4, 4), (150, 150, 150))

    # glTF/trimesh expects V flipped relative to OBJ's convention.
    uvs_gl = uvs.copy()
    uvs_gl[:, 1] = 1.0 - uvs_gl[:, 1]

    material = trimesh.visual.material.PBRMaterial(
        baseColorTexture=texture,
        metallicFactor=0.0,
        roughnessFactor=0.8,
    )
    visual = trimesh.visual.TextureVisuals(uv=uvs_gl, material=material)

    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, visual=visual, process=False)

    buffer = io.BytesIO()
    mesh.export(buffer, file_type="glb")
    return buffer.getvalue()
