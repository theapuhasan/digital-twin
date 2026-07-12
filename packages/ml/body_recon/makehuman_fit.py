"""Fits a body mesh from a gender score and target height, using MakeHuman's
CC0 base mesh + macrodetails target deltas (see assets/makehuman/LICENSE_NOTE.md).

Deliberately simplified vs. MakeHuman's own multi-axis corner-interpolation
algorithm (which also blends age/muscle/weight): Phase 1 only blends gender,
using an ethnicity-neutral average (equal mix of the african/asian/caucasian
"young adult" corner targets) as the base shape, then uniformly rescales for
height. Muscle/weight sliders are a documented future enhancement, not
something this MVP attempts.
"""

from pathlib import Path

import numpy as np

from .obj_io import build_render_mesh, load_raw_obj
from .target_loader import load_target

ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "makehuman"

_ETHNICITIES = ["african", "asian", "caucasian"]


def _load_neutral_gender_target(gender: str, vertex_count: int) -> np.ndarray:
    """Average of the 3 ethnicity corner targets for a given gender, at the
    'young' age band. This is our stand-in for MakeHuman's finer-grained
    age/ethnicity blending - deliberately coarse for Phase 1."""
    deltas = np.zeros((vertex_count, 3), dtype=np.float32)
    for ethnicity in _ETHNICITIES:
        path = ASSETS_DIR / f"{ethnicity}-{gender}-young.target"
        deltas += load_target(path, vertex_count)
    return deltas / len(_ETHNICITIES)


def fit_body_mesh(gender_score: float, height_cm: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """gender_score: 0.0 (female) - 1.0 (male). height_cm: target real-world height.
    Returns (vertices, uvs, faces) of a triangulated, textured-UV mesh."""
    gender_score = float(np.clip(gender_score, 0.0, 1.0))

    raw = load_raw_obj(ASSETS_DIR / "base.obj")
    n = raw.positions.shape[0]

    female_delta = _load_neutral_gender_target("female", n)
    male_delta = _load_neutral_gender_target("male", n)
    blended_delta = (1 - gender_score) * female_delta + gender_score * male_delta

    blended_positions = raw.positions + blended_delta

    vertices, uvs, faces = build_render_mesh(raw, blended_positions)

    # Uniform rescale to match the requested real-world height (meters).
    current_height_m = float(vertices[:, 1].max() - vertices[:, 1].min())
    target_height_m = height_cm / 100.0
    if current_height_m > 1e-6:
        scale = target_height_m / current_height_m
        vertices = vertices * scale

    return vertices, uvs, faces
