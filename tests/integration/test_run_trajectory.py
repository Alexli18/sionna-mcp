"""T049: Integration test for run_trajectory + label.json 5 fields (FR-024)."""
import importlib
import json
import os
from pathlib import Path
from unittest.mock import MagicMock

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
    import sionna_mcp.simulations.compute_paths as cp_mod
    cp_mod._srt = None


@pytest.fixture(scope="module")
def tmp_artifacts(tmp_path_factory):
    d = tmp_path_factory.mktemp("traj_artifacts")
    _setup_env(d)
    yield d


@pytest.fixture(scope="module")
def trajectory_scene(tmp_artifacts):
    import sionna.rt as srt

    scene = srt.load_scene(srt.scene.etoile)
    scene.frequency = 3.5e9

    tx = srt.Transmitter(name="tx0", position=[10.0, 0.0, 10.0])
    drone_rx = srt.Receiver(name="drone0_rx", position=[0.0, 0.0, 5.0])
    scene.add(tx)
    scene.add(drone_rx)

    arr = srt.PlanarArray(num_rows=1, num_cols=1, vertical_spacing=0.5,
                          horizontal_spacing=0.5, pattern="iso", polarization="V")
    scene.tx_array = arr
    scene.rx_array = arr
    return scene


def test_run_trajectory_3_samples(trajectory_scene, tmp_artifacts):
    from sionna_mcp.services.artifact_store import ArtifactStore
    from sionna_mcp.services.scene_manager import NodeMeta
    from sionna_mcp.simulations.run_trajectory import execute_trajectory

    store = ArtifactStore()
    ds_dir = store.dataset_dir("traj_test")

    drone_meta = NodeMeta(
        node_id="drone0_rx",
        node_type="drone_rx",
        position=[0.0, 0.0, 5.0],
        orientation=[0.0, 0.0, 0.0],
        velocity=[1.0, 0.0, 0.0],
    )

    scene_entry = MagicMock()
    scene_entry.carrier_freq = 3.5e9
    scene_entry.tx_array_config = None

    positions = [[0.0, 0.0, 5.0], [2.0, 0.0, 5.0], [4.0, 0.0, 5.0]]
    samples, _ = execute_trajectory(
        scene=trajectory_scene,
        scene_id="test_scene",
        tx_ids=["tx0"],
        drone_rx_id="drone0_rx",
        drone_rx_meta=drone_meta,
        sionna_scene_entry=scene_entry,
        positions=positions,
        orientation_mode="fixed",
        extract_types=["csi"],
        num_subcarriers=32,
        bandwidth_hz=50e6,
        max_depth=2,
        max_runtime_seconds=120,
        dataset_dir=ds_dir,
        artifact_store=store,
    )

    assert len(samples) == 3
    for i in range(3):
        sample_dir = ds_dir / f"sample_{i:04d}"
        assert sample_dir.exists(), f"sample_{i:04d} directory missing"
        assert (sample_dir / "label.json").exists(), f"label.json missing for sample {i}"


def test_label_json_has_all_5_fields(trajectory_scene, tmp_artifacts):
    """FR-024: label.json must contain all 5 required fields."""
    from sionna_mcp.services.artifact_store import ArtifactStore
    from sionna_mcp.services.scene_manager import NodeMeta
    from sionna_mcp.simulations.run_trajectory import execute_trajectory

    store = ArtifactStore()
    ds_dir = store.dataset_dir("label_fields_test")

    drone_meta = NodeMeta(
        node_id="drone0_rx",
        node_type="drone_rx",
        position=[0.0, 0.0, 5.0],
        orientation=[0.0, 0.0, 0.0],
        velocity=[1.0, 0.0, 0.0],
    )

    scene_entry = MagicMock()
    scene_entry.carrier_freq = 3.5e9
    scene_entry.tx_array_config = None

    execute_trajectory(
        scene=trajectory_scene,
        scene_id="label_scene",
        tx_ids=["tx0"],
        drone_rx_id="drone0_rx",
        drone_rx_meta=drone_meta,
        sionna_scene_entry=scene_entry,
        positions=[[0.0, 0.0, 5.0]],
        orientation_mode="fixed",
        extract_types=["csi"],
        num_subcarriers=16,
        bandwidth_hz=20e6,
        max_depth=2,
        max_runtime_seconds=60,
        dataset_dir=ds_dir,
        artifact_store=store,
    )  # returns (samples, meta) — only checking label.json side effects

    label_path = ds_dir / "sample_0000" / "label.json"
    assert label_path.exists()
    label = json.loads(label_path.read_text())

    required_fields = {"position", "orientation", "velocity", "timestamp_utc", "scene_id"}
    missing = required_fields - set(label.keys())
    assert not missing, f"Missing label fields: {missing}"
