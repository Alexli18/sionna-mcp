"""T048: Integration test for compute_paths + extract_csi + byte-identity (SC-003)."""
import importlib
import os
from pathlib import Path

import numpy as np
import pytest

sionna = pytest.importorskip("sionna", reason="Sionna not installed")
sionna_rt = pytest.importorskip("sionna.rt", reason="sionna.rt not available")


def _setup_env(tmp_path: Path) -> None:
    os.environ["SIONNA_ARTIFACTS_ROOT"] = str(tmp_path)
    os.environ["SIONNA_SCENES_ROOT"] = str(tmp_path / "scenes")
    (tmp_path / "scenes").mkdir(exist_ok=True)
    (tmp_path / "logs").mkdir(exist_ok=True)
    import sionna_mcp.config as cfg_mod
    importlib.reload(cfg_mod)
    import sionna_mcp.services.artifact_store as store_mod
    importlib.reload(store_mod)
    # Reset lazy srt module so variant is re-initialized
    import sionna_mcp.simulations.compute_paths as cp_mod
    cp_mod._srt = None


@pytest.fixture(scope="module")
def tmp_artifacts(tmp_path_factory):
    d = tmp_path_factory.mktemp("artifacts")
    _setup_env(d)
    yield d


@pytest.fixture(scope="module")
def scene_with_nodes(tmp_artifacts):
    import sionna.rt as srt

    scene = srt.load_scene(srt.scene.etoile)
    scene.frequency = 3.5e9

    tx = srt.Transmitter(name="tx0", position=[10.0, 0.0, 10.0])
    rx = srt.Receiver(name="rx0", position=[-10.0, 0.0, 10.0])
    scene.add(tx)
    scene.add(rx)

    arr = srt.PlanarArray(num_rows=1, num_cols=1, vertical_spacing=0.5,
                          horizontal_spacing=0.5, pattern="iso", polarization="V")
    scene.tx_array = arr
    scene.rx_array = arr
    return scene


def test_compute_paths_returns_paths(scene_with_nodes):
    from sionna_mcp.services.job_manager import PathsConfig
    from sionna_mcp.simulations.compute_paths import run_compute_paths

    cfg = PathsConfig(
        max_depth=2, los=True, reflection=True, diffraction=False,
        scattering=False, max_runtime_seconds=120, seed=42,
    )
    paths, elapsed = run_compute_paths(scene_with_nodes, cfg, timeout_s=120)
    assert paths is not None
    assert elapsed > 0


def test_extract_csi_shape_and_dtype(scene_with_nodes, tmp_artifacts):
    importlib.reload(__import__("sionna_mcp.services.artifact_store", fromlist=["ArtifactStore"]))
    from sionna_mcp.services.artifact_store import ArtifactStore
    from sionna_mcp.services.job_manager import PathsConfig
    from sionna_mcp.simulations.compute_paths import run_compute_paths
    from sionna_mcp.simulations.extract_csi import extract_csi

    store = ArtifactStore()
    cfg = PathsConfig(
        max_depth=2, los=True, reflection=True, diffraction=False,
        scattering=False, max_runtime_seconds=120, seed=42,
    )
    paths, _ = run_compute_paths(scene_with_nodes, cfg, timeout_s=120)
    job_dir = store.job_dir("test_csi_shape")

    result = extract_csi(
        paths, 128, 100e6, 3.5e9, False, "complex", store, job_dir, tx_array_shape=(1, 1),
    )
    assert result["status"] == "success"
    shape = result["shape"]
    assert len(shape) == 4, f"Expected 4D shape, got {shape}"
    assert shape[2] == 128, f"Expected 128 subcarriers at dim 2, got {shape}"
    assert result["dtype"] == "complex64"

    csi_path = store.uri_to_path(result["artifact_uri"])
    assert csi_path.exists()
    csi_data = np.load(str(csi_path))
    assert csi_data.dtype == np.complex64


def test_byte_identity_sc003(scene_with_nodes, tmp_artifacts):
    """SC-003: Same seed, diffuse_reflection=False → reproducible CSI.

    With CUDA/OptiX: byte-identical.
    With LLVM (no OptiX, e.g. Jetson): numerically close (max diff < 1e-6).
    LLVM has non-deterministic FP rounding; CUDA is bitwise reproducible per-seed.
    """
    import mitsuba as mi
    import numpy as np

    from sionna_mcp.services.artifact_store import ArtifactStore
    from sionna_mcp.services.job_manager import PathsConfig
    from sionna_mcp.simulations.compute_paths import run_compute_paths
    from sionna_mcp.simulations.extract_csi import extract_csi

    store = ArtifactStore()
    cfg = PathsConfig(
        max_depth=2, los=True, reflection=True, diffraction=False,
        scattering=False, max_runtime_seconds=120, seed=42,
    )
    uris = []
    for i in range(2):
        paths, _ = run_compute_paths(scene_with_nodes, cfg, timeout_s=120)
        job_dir = store.job_dir(f"sc003_{i}")
        r = extract_csi(
            paths, 128, 100e6, 3.5e9, False, "complex", store, job_dir, tx_array_shape=(1, 1),
        )
        uris.append(store.uri_to_path(r["artifact_uri"]))

    data0 = np.load(str(uris[0]))
    data1 = np.load(str(uris[1]))
    variant = mi.variant() or ""
    if "cuda" in variant:
        assert uris[0].read_bytes() == uris[1].read_bytes(), \
            "SC-003: CUDA CSI must be byte-identical with fixed seed"
    else:
        # LLVM: numerically reproducible within floating-point tolerance
        max_diff = float(np.max(np.abs(data0 - data1)))
        assert max_diff < 1e-6, \
            f"SC-003: LLVM CSI max diff {max_diff:.2e} exceeds 1e-6 tolerance"
