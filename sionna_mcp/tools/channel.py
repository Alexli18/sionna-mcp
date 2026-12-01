from __future__ import annotations

from pathlib import Path

from ..limits import check_subcarriers
from ..schemas.errors import make_error
from ..services.artifact_store import artifact_store
from ..services.job_manager import job_registry
from ..services.scene_manager import MCPError, scene_registry
from ..simulations.extract_cfr import extract_cfr
from ..simulations.extract_cir import extract_cir
from ..simulations.extract_csi import extract_csi


def _get_carrier_freq(job_entry) -> float:
    scene_entry = scene_registry.get(job_entry.scene_id)
    if scene_entry is None:
        raise MCPError("SCENE_NOT_LOADED", f"Scene '{job_entry.scene_id}' no longer loaded.")
    return scene_entry.carrier_freq


def _tx_array_shape(job_entry) -> tuple[int, int] | None:
    scene_entry = scene_registry.get(job_entry.scene_id)
    if scene_entry and scene_entry.tx_array_config:
        c = scene_entry.tx_array_config
        return (c.num_rows, c.num_cols)
    return None


def extract_cir_tool(job_id: str, normalize: bool = False) -> dict:
    """Extract Channel Impulse Response (CIR) from a completed ray tracing job."""
    try:
        job = job_registry.require(job_id)
        job_dir = Path(job.artifacts_dir)
        return extract_cir(job.sionna_paths, normalize, artifact_store, job_dir)
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", str(e))


def extract_cfr_tool(
    job_id: str,
    num_subcarriers: int = 128,
    bandwidth_hz: float = 100e6,
    normalize: bool = False,
) -> dict:
    """Extract Channel Frequency Response (CFR) from a completed ray tracing job."""
    if err := check_subcarriers(num_subcarriers):
        return err
    try:
        job = job_registry.require(job_id)
        carrier_freq = _get_carrier_freq(job)
        job_dir = Path(job.artifacts_dir)
        return extract_cfr(
            job.sionna_paths, num_subcarriers, bandwidth_hz, carrier_freq,
            normalize, artifact_store, job_dir,
        )
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", str(e))


def extract_csi_tool(
    job_id: str,
    num_subcarriers: int = 128,
    bandwidth_hz: float = 100e6,
    normalize: bool = False,
    format: str = "complex",
) -> dict:
    """Extract Channel State Information (CSI) with canonical shape [N_tx, N_rx, N_sub, N_ant]."""
    if err := check_subcarriers(num_subcarriers):
        return err
    try:
        job = job_registry.require(job_id)
        carrier_freq = _get_carrier_freq(job)
        tx_shape = _tx_array_shape(job)
        job_dir = Path(job.artifacts_dir)
        return extract_csi(
            job.sionna_paths, num_subcarriers, bandwidth_hz, carrier_freq,
            normalize, format, artifact_store, job_dir, tx_shape,
        )
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", str(e))
