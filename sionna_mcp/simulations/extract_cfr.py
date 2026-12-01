from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from ..services.artifact_store import ArtifactStore
from ..services.scene_manager import MCPError


def _frequencies_drjit(freqs_np: np.ndarray) -> Any:
    """Convert numpy float array to drjit/mitsuba Float for cfr()."""
    try:
        import mitsuba as mi
        return mi.Float(freqs_np.tolist())
    except Exception:
        return freqs_np


def extract_cfr(
    paths: Any,
    num_subcarriers: int,
    bandwidth_hz: float,
    carrier_freq_hz: float,
    normalize: bool,
    artifact_store: ArtifactStore,
    job_dir: Path,
) -> dict:
    """Extract CFR from Paths and save as NPY artifact.

    Sionna 1.x CFR shape: [T, N_tx, N_rx, N_tx_ant, N_rx_ant, N_freq]
    We squeeze time dim (T=0) and collapse antenna dims to get [N_tx, N_rx, N_freq].
    """
    freqs_np = np.linspace(
        carrier_freq_hz - bandwidth_hz / 2,
        carrier_freq_hz + bandwidth_hz / 2,
        num_subcarriers,
        dtype=np.float32,
    )
    freqs = _frequencies_drjit(freqs_np)

    try:
        cfr_raw = paths.cfr(frequencies=freqs, out_type="numpy")
    except Exception as e:
        raise MCPError("SIONNA_INTERNAL_ERROR", f"paths.cfr() failed: {e}")

    # Sionna 1.2.2 actual cfr shape: [N_rx, N_tx, N_rx_ant, N_tx_ant, T, N_freq]
    # Target canonical (after T squeeze): [N_tx, N_rx, N_tx_ant, N_rx_ant, N_freq]
    if cfr_raw.ndim == 6:
        # squeeze T dim (axis=4), then permute to [N_tx, N_rx, N_tx_ant, N_rx_ant, N_freq]
        cfr = cfr_raw.squeeze(4).transpose(1, 0, 3, 2, 4)
    elif cfr_raw.ndim == 5:
        # shape [N_rx, N_tx, N_rx_ant, N_tx_ant, N_freq] — just permute
        cfr = cfr_raw.transpose(1, 0, 3, 2, 4)
    elif cfr_raw.ndim == 3:
        # [N_rx, N_tx, N_freq] → permute to [N_tx, N_rx, N_freq]
        cfr = cfr_raw.transpose(1, 0, 2)
    else:
        cfr = cfr_raw
    cfr = cfr.astype(np.complex64)

    if normalize and np.max(np.abs(cfr)) > 0:
        cfr = cfr / np.max(np.abs(cfr))

    cfr_path = job_dir / "cfr.npy"
    artifact_store.save_npy(cfr_path, cfr)
    uri = artifact_store.path_to_uri(cfr_path)

    return {
        "status": "success",
        "artifact_uri": uri,
        "shape": list(cfr.shape),
        "dtype": str(cfr.dtype),
        "num_subcarriers": num_subcarriers,
        "bandwidth_hz": bandwidth_hz,
        "carrier_frequency_hz": carrier_freq_hz,
    }
