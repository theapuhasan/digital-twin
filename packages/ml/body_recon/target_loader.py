"""Parses MakeHuman .target files: sparse per-vertex (dx, dy, dz) offsets
relative to the base mesh. Format is `<vertex_index> <dx> <dy> <dz>` per
line, with '#' comments and blank lines interspersed."""

from pathlib import Path

import numpy as np


def load_target(path: Path, vertex_count: int) -> np.ndarray:
    """Returns a (vertex_count, 3) dense delta array (zeros where the target
    doesn't touch a vertex)."""
    deltas = np.zeros((vertex_count, 3), dtype=np.float32)
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            idx = int(parts[0])
            deltas[idx] = [float(parts[1]), float(parts[2]), float(parts[3])]
    return deltas
