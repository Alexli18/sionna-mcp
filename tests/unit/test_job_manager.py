"""T046: Unit tests for JobRegistry."""
from unittest.mock import MagicMock

import pytest

from sionna_mcp.services.job_manager import JobEntry, JobRegistry, PathsConfig
from sionna_mcp.services.scene_manager import MCPError


def _make_config() -> PathsConfig:
    return PathsConfig(
        max_depth=5, los=True, reflection=True,
        diffraction=False, scattering=False,
        max_runtime_seconds=120, seed=None,
    )


def _make_entry(job_id: str) -> JobEntry:
    return JobEntry(
        job_id=job_id,
        scene_id="s1",
        tx_ids=["tx1"],
        rx_ids=["rx1"],
        config=_make_config(),
        num_paths=10,
        runtime_seconds=0.5,
        sionna_paths=MagicMock(),
        artifacts_dir="/tmp/jobs/" + job_id,
    )


def test_require_raises_on_unknown():
    reg = JobRegistry()
    with pytest.raises(MCPError) as exc:
        reg.require("bad_job")
    assert exc.value.code == "JOB_NOT_FOUND"


def test_create_and_get():
    reg = JobRegistry()
    entry = _make_entry("job_001")
    reg.create("job_001", entry)
    assert reg.get("job_001") is entry


def test_job_id_uniqueness():
    reg = JobRegistry()
    e1 = _make_entry("j1")
    e2 = _make_entry("j2")
    reg.create("j1", e1)
    reg.create("j2", e2)
    assert reg.list_ids() == ["j1", "j2"]


def test_overwrite_job():
    reg = JobRegistry()
    e1 = _make_entry("j1")
    e2 = _make_entry("j1")
    reg.create("j1", e1)
    reg.create("j1", e2)
    assert reg.require("j1") is e2
