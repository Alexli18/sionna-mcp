from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from ..services.artifact_store import ArtifactStore
from .extract_cfr import extract_cfr


def extract_csi(
    paths: Any,
    num_subcarriers: int,
    bandwidth_hz: float,
    carrier_freq_hz: float,
    normalize: bool,
    format: str,
    artifact_store: ArtifactStore,
    job_dir: Path,
    tx_array_shape: tuple[int, int] | None = None,
) -> dict:
    """Extract CSI with canonical shape [N_tx, N_rx, N_sub, N_ant] as complex64.

    Sionna 1.x CFR shape after T squeeze: [N_tx, N_rx, N_tx_ant, N_rx_ant, N_freq]
    Canonical target:                       [N_tx, N_rx, N_sub,   N_ant]
    where N_ant = N_tx_ant * N_rx_ant (virtual MIMO antenna product).
    """
    extract_cfr(
        paths, num_subcarriers, bandwidth_hz, carrier_freq_hz,
        normalize=False, artifact_store=artifact_store, job_dir=job_dir,
    )
    cfr = artifact_store.load_npy(job_dir / "cfr.npy")
    # cfr shape: [N_tx, N_rx, N_tx_ant, N_rx_ant, N_freq] (after T squeeze in extract_cfr)

    if cfr.ndim == 5:
        # [N_tx, N_rx, N_tx_ant, N_rx_ant, N_freq]
        n_tx, n_rx, n_tx_ant, n_rx_ant, n_freq = cfr.shape
        n_ant = n_tx_ant * n_rx_ant
        # Merge antenna dims: [N_tx, N_rx, N_ant, N_freq] → permute to [N_tx, N_rx, N_freq, N_ant]
        csi = cfr.reshape(n_tx, n_rx, n_ant, n_freq).transpose(0, 1, 3, 2)
    elif cfr.ndim == 3:
        # [N_tx, N_rx, N_freq] — no antenna dim
        n_tx, n_rx, n_freq = cfr.shape
        csi = cfr[:, :, :, np.newaxis]  # [N_tx, N_rx, N_freq, 1]
    else:
        csi = cfr

    csi = csi.astype(np.complex64)

    if normalize and np.max(np.abs(csi)) > 0:
        csi = csi / np.max(np.abs(csi))

    if format == "magnitude":
        out = np.abs(csi).astype(np.float32)
        dtype_str = "float32"
    elif format == "phase":
        out = np.angle(csi).astype(np.float32)
        dtype_str = "float32"
    else:
        out = csi
        dtype_str = "complex64"

    csi_path = job_dir / "csi.npy"
    artifact_store.save_npy(csi_path, out)

    meta = {"shape": list(out.shape), "dtype": dtype_str, "format": format}
    artifact_store.save_json(csi_path.with_suffix(".meta.json"), meta)

    uri = artifact_store.path_to_uri(csi_path)
    return {
        "status": "success",
        "artifact_uri": uri,
        "shape": list(out.shape),
        "dtype": dtype_str,
        "format": format,
        "num_subcarriers": num_subcarriers,
    }
