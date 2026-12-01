from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any


@dataclass
class PropellerConfig:
    propeller_rpm: float
    num_blades: int = 2
    propeller_ids: list[str] = field(default_factory=list)
    trajectory_dt_s: float = 0.01


def blade_rate_hz(config: PropellerConfig) -> float:
    return config.num_blades * config.propeller_rpm / 60.0


def angle_at_step(config: PropellerConfig, step_i: int) -> float:
    """Rotation angle in radians at trajectory step i, continuous across steps."""
    return 2 * math.pi * blade_rate_hz(config) * step_i * config.trajectory_dt_s


def aliasing_check(config: PropellerConfig) -> tuple[bool, float]:
    """Return (aliasing_detected, max_safe_rpm)."""
    fs = 1.0 / config.trajectory_dt_s
    max_safe_rpm = 60.0 * fs / (2.0 * config.num_blades)
    aliased = config.propeller_rpm > max_safe_rpm
    return aliased, max_safe_rpm


def apply_propeller_rotation(
    scene: Any,
    config: PropellerConfig,
    step_i: int,
) -> str | None:
    """Rotate propeller objects in scene before PathSolver call.

    Returns a warning string if any propeller_ids were not found in the scene,
    otherwise None.
    """
    theta = angle_at_step(config, step_i)
    missing: list[str] = []

    for name in config.propeller_ids:
        if name in scene.objects:
            try:
                scene.objects[name].orientation = [0.0, float(theta), 0.0]
            except Exception:
                missing.append(name)
        else:
            missing.append(name)

    if missing:
        return f"Propeller objects not found in scene: {missing}. Rotation skipped for these."
    return None
