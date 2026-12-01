from __future__ import annotations

import math

from pydantic import BaseModel, Field, field_validator


class LoadSceneInput(BaseModel):
    scene_path: str = Field(..., description="Path relative to SIONNA_SCENES_ROOT or built-in scene name")
    scene_id: str = Field(..., min_length=1)
    carrier_frequency_hz: float = Field(..., gt=0)

    @field_validator("carrier_frequency_hz")
    @classmethod
    def must_be_finite(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("carrier_frequency_hz must be finite")
        return v

    @field_validator("scene_id")
    @classmethod
    def must_be_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("scene_id must not be blank")
        return v


class LoadSceneOutput(BaseModel):
    status: str = "success"
    scene_id: str
    object_count: int
    bounds: dict
    carrier_frequency_hz: float
    loaded_at: str


class InspectSceneInput(BaseModel):
    scene_id: str = Field(..., min_length=1)


class InspectSceneOutput(BaseModel):
    status: str = "success"
    scene_id: str
    scene_path: str
    carrier_frequency_hz: float
    object_count: int
    bounds: dict
    tx_nodes: list[dict]
    rx_nodes: list[dict]
    tx_array: dict | None
    rx_array: dict | None
    loaded_at: str
