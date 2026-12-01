from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field, field_validator


class NoiseConfig(BaseModel):
    """Persisted record of a noise injection run (sidecar to noise_config.json)."""
    snr_db: float
    phase_jitter_deg: float = 0.0
    seed: int | None = None
    input_uri: str = ""
    output_uri: str = ""
    snr_db_achieved: float = 0.0
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class InjectNoiseInput(BaseModel):
    artifact_uri: str = Field(..., min_length=1)
    snr_db: Any  # float or "inf" string
    phase_jitter_deg: float = Field(default=0.0, ge=0.0)
    seed: int | None = None

    @field_validator("snr_db", mode="before")
    @classmethod
    def parse_snr(cls, v: Any) -> float:
        if isinstance(v, str):
            if v.lower() == "inf":
                return math.inf
            raise ValueError(f"snr_db string must be 'inf', got '{v}'")
        val = float(v)
        if math.isinf(val) and val < 0:
            raise ValueError("snr_db must not be negative infinity")
        return val


class InjectNoiseOutput(BaseModel):
    status: str = "success"
    artifact_uri: str
    snr_db_requested: float
    snr_db_achieved: float
    phase_jitter_deg: float
    input_shape: list[int]
    num_samples: int
