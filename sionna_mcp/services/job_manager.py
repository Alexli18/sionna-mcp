from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .scene_manager import MCPError


@dataclass
class PathsConfig:
    max_depth: int
    los: bool
    reflection: bool
    diffraction: bool
    scattering: bool
    max_runtime_seconds: int
    seed: int | None


@dataclass
class JobEntry:
    job_id: str
    scene_id: str
    tx_ids: list[str]
    rx_ids: list[str]
    config: PathsConfig
    num_paths: int
    runtime_seconds: float
    sionna_paths: Any  # sionna Paths object
    artifacts_dir: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class JobRegistry:
    def __init__(self) -> None:
        self._jobs: dict[str, JobEntry] = {}

    def create(self, job_id: str, entry: JobEntry) -> None:
        self._jobs[job_id] = entry

    def get(self, job_id: str) -> JobEntry | None:
        return self._jobs.get(job_id)

    def require(self, job_id: str) -> JobEntry:
        entry = self._jobs.get(job_id)
        if entry is None:
            raise MCPError("JOB_NOT_FOUND", f"Job '{job_id}' not found.")
        return entry

    def list_ids(self) -> list[str]:
        return list(self._jobs.keys())


job_registry = JobRegistry()
