"""Serializes fitted mesh geometry (vertices/uvs/faces) so a later garment
job can re-texture the same avatar without redoing body-fitting."""

import io

import numpy as np


def save_mesh_npz(vertices: np.ndarray, uvs: np.ndarray, faces: np.ndarray) -> bytes:
    buffer = io.BytesIO()
    np.savez(buffer, vertices=vertices, uvs=uvs, faces=faces)
    return buffer.getvalue()


def load_mesh_npz(data: bytes) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    with np.load(io.BytesIO(data)) as npz:
        return npz["vertices"], npz["uvs"], npz["faces"]
