import time

from .apply_garment import run_apply_garment
from .build_avatar import run_build_avatar


def run_echo(payload: dict) -> dict:
    """Phase 0 proof task - no real ML yet, just proves the job pipeline works."""
    time.sleep(2)
    return {"echo": payload.get("message", "")}


TASKS = {
    "echo": run_echo,
    "build_avatar": run_build_avatar,
    "apply_garment": run_apply_garment,
}
