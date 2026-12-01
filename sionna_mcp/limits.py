"""Resource limits from the environment (SIONNA_MAX_DEPTH, SIONNA_MAX_SUBCARRIERS, SIONNA_MAX_TRAJECTORY).

Each check returns an error dict for the tool to return, or None when the request is within the limit.
"""
from __future__ import annotations

from .config import config
from .schemas.errors import make_error


def check_depth(max_depth: int) -> dict | None:
    if not 0 <= max_depth <= config.max_depth:
        return make_error("DEPTH_LIMIT_EXCEEDED",
                          f"max_depth={max_depth} is outside 0..{config.max_depth} (SIONNA_MAX_DEPTH).")
    return None


def check_subcarriers(num_subcarriers: int) -> dict | None:
    if not 1 <= num_subcarriers <= config.max_subcarriers:
        return make_error("SUBCARRIER_LIMIT_EXCEEDED",
                          f"num_subcarriers={num_subcarriers} is outside 1..{config.max_subcarriers} "
                          "(SIONNA_MAX_SUBCARRIERS).")
    return None


def check_trajectory(num_positions: int) -> dict | None:
    if num_positions > config.max_trajectory:
        return make_error("TRAJECTORY_LIMIT_EXCEEDED",
                          f"Trajectory has {num_positions} positions; maximum is {config.max_trajectory} "
                          "(SIONNA_MAX_TRAJECTORY).")
    return None
