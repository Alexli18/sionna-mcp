from __future__ import annotations

from pydantic import BaseModel, Field


class ComputePathsInput(BaseModel):
    scene_id: str = Field(..., min_length=1)
    tx_ids: list[str] = Field(..., min_length=1)
    rx_ids: list[str] = Field(..., min_length=1)
    max_depth: int = Field(default=5, ge=0, le=8)
    los: bool = True
    reflection: bool = True
    diffraction: bool = False
    scattering: bool = False
    max_runtime_seconds: int = Field(default=120, ge=1, le=3600)
    seed: int | None = None
