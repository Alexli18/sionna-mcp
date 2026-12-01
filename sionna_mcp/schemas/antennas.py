from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class SetAntennaArrayInput(BaseModel):
    scene_id: str = Field(..., min_length=1)
    target: Literal["tx", "rx"]
    array_type: Literal["planar"] = "planar"
    num_rows: int = Field(default=1, ge=1, le=16)
    num_cols: int = Field(default=1, ge=1, le=16)
    vertical_spacing: float = Field(default=0.5, gt=0)
    horizontal_spacing: float = Field(default=0.5, gt=0)
    pattern: Literal["iso", "dipole", "hw_dipole", "tr38901"] = "iso"
    polarization: Literal["V", "H", "VH", "cross"] = "V"
