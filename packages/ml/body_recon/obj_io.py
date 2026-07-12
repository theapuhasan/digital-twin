"""Minimal OBJ parsing tailored to MakeHuman's base.obj.

We can't just hand base.obj to trimesh: MakeHuman's target files address
vertices by their *raw* `v` line index, but a generic OBJ loader (including
trimesh) splits vertices at UV seams to give each rendered vertex a single
UV coordinate - which changes both the count and order of "vertices" vs.
the raw file. So we parse positions/UVs/faces ourselves, blend target
deltas against the raw (pre-split) position array, and only then do the
seam-splitting ourselves to build a renderable triangle mesh with correct
per-vertex UVs.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class RawObj:
    positions: np.ndarray  # (N, 3) - matches target file vertex indices
    uvs: np.ndarray  # (M, 2)
    # faces: list of quads, each a list of (position_index, uv_index) pairs
    faces: list[list[tuple[int, int]]]


def load_raw_obj(path: Path) -> RawObj:
    positions: list[list[float]] = []
    uvs: list[list[float]] = []
    faces: list[list[tuple[int, int]]] = []

    with open(path, "r") as f:
        for line in f:
            if line.startswith("v "):
                _, x, y, z = line.split()[:4]
                positions.append([float(x), float(y), float(z)])
            elif line.startswith("vt "):
                _, u, v = line.split()[:3]
                uvs.append([float(u), float(v)])
            elif line.startswith("f "):
                parts = line.split()[1:]
                face = []
                for part in parts:
                    v_idx, vt_idx = part.split("/")[:2]
                    # OBJ indices are 1-based
                    face.append((int(v_idx) - 1, int(vt_idx) - 1))
                faces.append(face)

    return RawObj(
        positions=np.array(positions, dtype=np.float32),
        uvs=np.array(uvs, dtype=np.float32),
        faces=faces,
    )


def build_render_mesh(raw: RawObj, blended_positions: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Splits vertices at UV seams and triangulates quads, using
    `blended_positions` (same indexing as raw.positions) instead of the
    original raw positions. Returns (vertices, uvs, triangle_faces)."""
    vertex_map: dict[tuple[int, int], int] = {}
    out_positions: list[list[float]] = []
    out_uvs: list[list[float]] = []
    out_faces: list[list[int]] = []

    def get_or_create(pair: tuple[int, int]) -> int:
        if pair not in vertex_map:
            v_idx, vt_idx = pair
            vertex_map[pair] = len(out_positions)
            out_positions.append(blended_positions[v_idx].tolist())
            out_uvs.append(raw.uvs[vt_idx].tolist())
        return vertex_map[pair]

    for face in raw.faces:
        out_idx = [get_or_create(pair) for pair in face]
        # fan-triangulate (works for the tris/quads MakeHuman's base.obj uses)
        for i in range(1, len(out_idx) - 1):
            out_faces.append([out_idx[0], out_idx[i], out_idx[i + 1]])

    return (
        np.array(out_positions, dtype=np.float32),
        np.array(out_uvs, dtype=np.float32),
        np.array(out_faces, dtype=np.int64),
    )
