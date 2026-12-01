from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class RunTrajectoryInput(BaseModel):
    scene_id: str = Field(..., min_length=1)
    tx_ids: list[str] = Field(..., min_length=1)
    drone_id: str = Field(..., min_length=1)
    positions: list[list[float]] = Field(..., min_length=1, max_length=1000)
    orientation_mode: Literal["fixed", "velocity_aligned"] = "fixed"
    extract: list[Literal["cir", "cfr", "csi"]] = ["csi"]
    num_subcarriers: int = Field(default=128, ge=1, le=4096)
    bandwidth_hz: float = Field(..., gt=0)
    max_depth: int = Field(default=5, ge=0, le=8)
    max_runtime_seconds: int = Field(default=120, ge=1, le=3600)
    # Micro-Doppler (optional — default 0 = disabled)
    propeller_rpm: float = Field(default=0.0, ge=0.0)
    num_blades: int = Field(default=2, ge=1)
    propeller_ids: list[str] = Field(default_factory=list)
    trajectory_dt_s: float = Field(default=0.01, gt=0.0)


class ExportDatasetInput(BaseModel):
    dataset_id: str = Field(..., min_length=1)
    format: Literal["npz"] = "npz"
