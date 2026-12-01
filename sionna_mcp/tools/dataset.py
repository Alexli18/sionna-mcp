from __future__ import annotations

import uuid

import numpy as np

from ..limits import check_depth, check_subcarriers, check_trajectory
from ..schemas.errors import make_error
from ..services.artifact_store import artifact_store
from ..services.scene_manager import MCPError, scene_registry
from ..simulations.run_trajectory import execute_trajectory


def get_artifact(uri: str) -> dict:
    """Retrieve metadata and local path for a sionna:// artifact URI."""
    try:
        return artifact_store.get_artifact_meta(uri)
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("INTERNAL_ERROR", str(e))


def run_trajectory(
    scene_id: str,
    tx_ids: list[str],
    drone_id: str,
    positions: list[list[float]],
    orientation_mode: str = "fixed",
    extract: list[str] | None = None,
    num_subcarriers: int = 128,
    bandwidth_hz: float = 100e6,
    max_depth: int = 5,
    max_runtime_seconds: int = 120,
    propeller_rpm: float = 0.0,
    num_blades: int = 2,
    propeller_ids: list[str] | None = None,
    trajectory_dt_s: float = 0.01,
) -> dict:
    """Generate labeled channel samples along a drone trajectory."""
    if extract is None:
        extract = ["csi"]
    if err := check_depth(max_depth) or check_subcarriers(num_subcarriers) or check_trajectory(len(positions)):
        return err
    try:
        entry = scene_registry.require(scene_id)
        drone_rx_id = f"{drone_id}_rx"
        if drone_rx_id not in entry.rx_nodes:
            return make_error("DRONE_NOT_FOUND", f"Drone '{drone_id}' not found. Add it with add_drone_receiver first.")
        for tx_id in tx_ids:
            if tx_id not in entry.tx_nodes:
                return make_error("TX_NOT_FOUND", f"Transmitter '{tx_id}' not found.")

        dataset_id = f"ds_{uuid.uuid4().hex[:8]}"
        ds_dir = artifact_store.dataset_dir(dataset_id)

        samples, micro_doppler_meta = execute_trajectory(
            scene=entry.sionna_scene,
            scene_id=scene_id,
            tx_ids=tx_ids,
            drone_rx_id=drone_rx_id,
            drone_rx_meta=entry.rx_nodes[drone_rx_id],
            sionna_scene_entry=entry,
            positions=positions,
            orientation_mode=orientation_mode,
            extract_types=extract,
            num_subcarriers=num_subcarriers,
            bandwidth_hz=bandwidth_hz,
            max_depth=max_depth,
            max_runtime_seconds=max_runtime_seconds,
            dataset_dir=ds_dir,
            artifact_store=artifact_store,
            propeller_rpm=propeller_rpm,
            num_blades=num_blades,
            propeller_ids=propeller_ids or [],
            trajectory_dt_s=trajectory_dt_s,
        )

        # Save dataset metadata
        artifact_store.save_json(ds_dir / "metadata.json", {
            "dataset_id": dataset_id,
            "scene_id": scene_id,
            "num_samples": len(samples),
            "extract": extract,
            "num_subcarriers": num_subcarriers,
            "bandwidth_hz": bandwidth_hz,
            "micro_doppler": micro_doppler_meta,
        })

        result: dict = {
            "status": "success",
            "dataset_id": dataset_id,
            "num_samples": len(samples),
            "dataset_dir": str(ds_dir),
        }
        if micro_doppler_meta["enabled"] or micro_doppler_meta["propeller_rpm"] > 0:
            result["micro_doppler"] = micro_doppler_meta
        return result
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", str(e))


def export_dataset(dataset_id: str, format: str = "npz") -> dict:
    """Bundle all CSI samples from a dataset into a single NPZ file."""
    try:
        ds_dir = artifact_store.dataset_dir(dataset_id)
        meta_path = ds_dir / "metadata.json"
        if not meta_path.exists():
            return make_error("DATASET_NOT_FOUND", f"Dataset '{dataset_id}' not found.")

        meta = artifact_store.load_json(meta_path)
        num_samples = meta.get("num_samples", 0)

        arrays: dict[str, np.ndarray] = {}
        labels = []
        for i in range(num_samples):
            sample_dir = ds_dir / f"sample_{i:04d}"
            csi_path = sample_dir / "csi.npy"
            label_path = sample_dir / "label.json"
            if csi_path.exists():
                arrays[f"sample_{i:04d}"] = artifact_store.load_npy(csi_path)
            if label_path.exists():
                labels.append(artifact_store.load_json(label_path))

        export_dir = artifact_store.export_dir()
        export_path = export_dir / f"{dataset_id}.npz"
        artifact_store.save_npz(export_path, **arrays)

        # Save labels alongside
        if labels:
            artifact_store.save_json(export_dir / f"{dataset_id}_labels.json", {"labels": labels})

        uri = artifact_store.path_to_uri(export_path)
        return {
            "status": "success",
            "dataset_id": dataset_id,
            "export_uri": uri,
            "num_samples": len(arrays),
            "export_path": str(export_path),
        }
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("INTERNAL_ERROR", str(e))
