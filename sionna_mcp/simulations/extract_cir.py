from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from ..services.artifact_store import ArtifactStore
from ..services.scene_manager import MCPError


def extract_cir(
    paths: Any,
    normalize: bool,
    artifact_store: ArtifactStore,
    job_dir: Path,
) -> dict:
    """Extract CIR from a Paths object and save as NPZ artifact.

    Sionna 1.x cir() returns (a, tau) where:
    - a.shape:   [T, N_tx, N_rx, N_tx_ant, N_paths, N_rx_ant] complex64
    - tau.shape: [N_tx, N_rx, N_paths] float32
    """
    try:
        a, tau = paths.cir(out_type="numpy")
    except Exception as e:
        raise MCPError("SIONNA_INTERNAL_ERROR", f"paths.cir() failed: {e}")

    if normalize and a is not None and np.max(np.abs(a)) > 0:
        a = a / np.max(np.abs(a))

    a = a.astype(np.complex64) if a is not None else np.array([], dtype=np.complex64)
    tau = tau.astype(np.float32) if tau is not None else np.array([], dtype=np.float32)

    cir_path = job_dir / "cir.npz"
    artifact_store.save_npz(cir_path, a=a, tau=tau)
    uri = artifact_store.path_to_uri(cir_path)

    # num_paths is last dim of tau: [N_tx, N_rx, N_paths]
    num_paths = int(tau.shape[-1]) if tau.ndim > 0 and tau.size > 0 else 0

    return {
        "status": "success",
        "artifact_uri": uri,
        "num_paths": num_paths,
        "delay_unit": "seconds",
        "shape_a": list(a.shape),
        "shape_tau": list(tau.shape),
    }
