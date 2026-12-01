from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Vec3(BaseModel):
    x: float
    y: float
    z: float

    @field_validator("x", "y", "z")
    @classmethod
    def must_be_finite(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("Vec3 components must be finite (no NaN/Inf)")
        return v

    def to_list(self) -> list[float]:
        return [self.x, self.y, self.z]


class AddTransmitterInput(BaseModel):
    scene_id: str = Field(..., min_length=1)
    tx_id: str = Field(..., min_length=1)
    position: list[float] = Field(..., min_length=3, max_length=3)
    orientation: list[float] = Field(default=[0.0, 0.0, 0.0], min_length=3, max_length=3)
    power_dbm: float = Field(default=0.0, ge=-100, le=100)

    @field_validator("position", "orientation")
    @classmethod
    def must_be_finite_list(cls, v: list[float]) -> list[float]:
        for x in v:
            if not math.isfinite(x):
                raise ValueError("All values must be finite (no NaN/Inf)")
        return v


class AddReceiverInput(BaseModel):
    scene_id: str = Field(..., min_length=1)
    rx_id: str = Field(..., min_length=1)
    position: list[float] = Field(..., min_length=3, max_length=3)
    orientation: list[float] = Field(default=[0.0, 0.0, 0.0], min_length=3, max_length=3)

    @field_validator("position", "orientation")
    @classmethod
    def must_be_finite_list(cls, v: list[float]) -> list[float]:
        for x in v:
            if not math.isfinite(x):
                raise ValueError("All values must be finite (no NaN/Inf)")
        return v


class AddDroneReceiverInput(BaseModel):
    scene_id: str = Field(..., min_length=1)
    drone_id: str = Field(..., min_length=1)
    position: list[float] = Field(..., min_length=3, max_length=3)
    orientation: list[float] = Field(default=[0.0, 0.0, 0.0], min_length=3, max_length=3)
    velocity: list[float] = Field(default=[0.0, 0.0, 0.0], min_length=3, max_length=3)
    antenna_offset: list[float] = Field(default=[0.0, 0.0, 0.0], min_length=3, max_length=3)

    @field_validator("position", "orientation", "velocity", "antenna_offset")
    @classmethod
    def must_be_finite_list(cls, v: list[float]) -> list[float]:
        for x in v:
            if not math.isfinite(x):
                raise ValueError("All values must be finite (no NaN/Inf)")
        return v


class UpdateNodePoseInput(BaseModel):
    scene_id: str = Field(..., min_length=1)
    node_id: str = Field(..., min_length=1)
    position: list[float] | None = Field(default=None, min_length=3, max_length=3)
    orientation: list[float] | None = Field(default=None, min_length=3, max_length=3)
    node_type: Literal["transmitter", "receiver"] = "receiver"

    @field_validator("position", "orientation")
    @classmethod
    def must_be_finite_list(cls, v: list[float] | None) -> list[float] | None:
        if v is None:
            return v
        for x in v:
            if not math.isfinite(x):
                raise ValueError("All values must be finite (no NaN/Inf)")
        return v
