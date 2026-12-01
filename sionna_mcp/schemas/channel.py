from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ExtractCIRInput(BaseModel):
    job_id: str = Field(..., min_length=1)
    normalize: bool = False


class ExtractCFRInput(BaseModel):
    job_id: str = Field(..., min_length=1)
    num_subcarriers: int = Field(default=128, ge=1, le=4096)
    bandwidth_hz: float = Field(..., gt=0)
    normalize: bool = False


class ExtractCSIInput(BaseModel):
    job_id: str = Field(..., min_length=1)
    num_subcarriers: int = Field(default=128, ge=1, le=4096)
    bandwidth_hz: float = Field(..., gt=0)
    normalize: bool = False
    format: Literal["complex", "magnitude", "phase"] = "complex"
