from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from ..services.artifact_store import ArtifactStore
from ..services.scene_manager import MCPError


def _measure_snr(csi: np.ndarray, noise: np.ndarray) -> float:
    """Measure actual SNR = P_signal / P_noise."""
    p_signal = float(np.mean(np.abs(csi) ** 2))
    p_noise = float(np.mean(np.abs(noise) ** 2))
    if p_noise == 0:
        return math.inf
    return 10 * math.log10(p_signal / p_noise)


def _inject_single(
    csi: np.ndarray,
    snr_db: float,
    jitter_deg: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, float]:
    """Add AWGN + phase jitter to a complex64 CSI array.

    Returns (noisy_csi, snr_db_achieved).
    """
    csi = csi.astype(np.complex64)

    # AWGN
    if math.isinf(snr_db) and snr_db > 0:
        noisy = csi.copy()
        awgn = np.zeros_like(csi)
    else:
        p_signal = float(np.mean(np.abs(csi) ** 2))
        p_noise = p_signal / (10 ** (snr_db / 10))
        std = math.sqrt(p_noise / 2)
        noise_re = rng.normal(0.0, std, csi.shape).astype(np.float32)
        noise_im = rng.normal(0.0, std, csi.shape).astype(np.float32)
        awgn = (noise_re + 1j * noise_im).astype(np.complex64)
        noisy = csi + awgn

    # Phase jitter
    if jitter_deg > 0:
        jitter_std_rad = jitter_deg * math.pi / 180.0
        phi = rng.normal(0.0, jitter_std_rad, csi.shape).astype(np.float32)
        noisy = (noisy * np.exp(1j * phi)).astype(np.complex64)

    # Validate
    if np.any(np.isnan(noisy)) or np.any(np.isinf(noisy)):
        raise MCPError("SIONNA_INTERNAL_ERROR", "inject_noise produced NaN/Inf values")

    snr_achieved = _measure_snr(csi, awgn) if not (math.isinf(snr_db) and snr_db > 0) else math.inf
    return noisy, snr_achieved


def inject_noise_file(
    in_path: Path,
    out_path: Path,
    snr_db: float,
    jitter_deg: float,
    rng: np.random.Generator,
    store: ArtifactStore,
) -> tuple[list[int], float]:
    """Inject noise into a single csi.npy file. Returns (shape, snr_achieved)."""
    if not in_path.exists():
        raise MCPError("ARTIFACT_NOT_FOUND", f"CSI file not found: {in_path}")

    csi = np.load(str(in_path))
    noisy, snr_achieved = _inject_single(csi, snr_db, jitter_deg, rng)

    store.save_npy(out_path, noisy)
    return list(csi.shape), snr_achieved


def inject_noise_batch(
    dataset_dir: Path,
    snr_db: float,
    jitter_deg: float,
    seed: int | None,
    store: ArtifactStore,
) -> dict:
    """Inject noise into all sample_*/csi.npy files in a dataset directory."""
    sample_dirs = sorted(dataset_dir.glob("sample_*/csi.npy"))
    if not sample_dirs:
        raise MCPError("ARTIFACT_NOT_FOUND", f"No sample_*/csi.npy found in {dataset_dir}")

    rng = np.random.default_rng(seed)
    total_shape: list[int] = []
    snr_values: list[float] = []

    for csi_path in sample_dirs:
        out_path = csi_path.parent / "csi_noisy.npy"
        shape, snr_ach = inject_noise_file(csi_path, out_path, snr_db, jitter_deg, rng, store)
        total_shape = shape
        snr_values.append(snr_ach)

    mean_snr = float(np.mean([s for s in snr_values if not math.isinf(s)])) if snr_values else math.inf
    if all(math.isinf(s) for s in snr_values):
        mean_snr = math.inf

    return {
        "num_samples": len(sample_dirs),
        "input_shape": total_shape,
        "snr_db_achieved": mean_snr,
    }
