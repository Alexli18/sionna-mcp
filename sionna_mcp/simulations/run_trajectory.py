from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..services.artifact_store import ArtifactStore
from ..services.job_manager import PathsConfig
from ..services.scene_manager import MCPError, NodeMeta
from .compute_paths import run_compute_paths
from .extract_cfr import extract_cfr
from .extract_cir import extract_cir
from .extract_csi import extract_csi
from .propeller_rotation import PropellerConfig, aliasing_check, apply_propeller_rotation, blade_rate_hz


@dataclass
class SampleResult:
    index: int
    position: list[float]
    orientation: list[float]
    velocity: list[float]
    artifacts: dict[str, str]  # type → URI


def execute_trajectory(
    scene: Any,
    scene_id: str,
    tx_ids: list[str],
    drone_rx_id: str,
    drone_rx_meta: NodeMeta,
    sionna_scene_entry: Any,
    positions: list[list[float]],
    orientation_mode: str,
    extract_types: list[str],
    num_subcarriers: int,
    bandwidth_hz: float,
    max_depth: int,
    max_runtime_seconds: int,
    dataset_dir: Path,
    artifact_store: ArtifactStore,
    propeller_rpm: float = 0.0,
    num_blades: int = 2,
    propeller_ids: list[str] | None = None,
    trajectory_dt_s: float = 0.01,
) -> tuple[list[SampleResult], dict]:
    """Loop over trajectory positions, compute paths, extract channel data, save labeled samples."""
    carrier_freq = sionna_scene_entry.carrier_freq
    tx_array_cfg = sionna_scene_entry.tx_array_config
    tx_array_shape = (tx_array_cfg.num_rows, tx_array_cfg.num_cols) if tx_array_cfg else None

    # Micro-Doppler setup
    propeller_cfg: PropellerConfig | None = None
    micro_doppler_enabled = False
    micro_doppler_warning: str | None = None
    aliasing_detected = False
    max_safe_rpm: float | None = None
    blade_hz: float | None = None

    if propeller_rpm > 0 and propeller_ids:
        propeller_cfg = PropellerConfig(
            propeller_rpm=propeller_rpm,
            num_blades=num_blades,
            propeller_ids=propeller_ids or [],
            trajectory_dt_s=trajectory_dt_s,
        )
        aliasing_detected, max_safe_rpm = aliasing_check(propeller_cfg)
        if aliasing_detected:
            micro_doppler_warning = (
                f"Propeller aliasing detected. Requested RPM {propeller_rpm:.0f} exceeds "
                f"max safe {max_safe_rpm:.0f} RPM. Falling back to macro-Doppler only."
            )
            propeller_cfg = None
        else:
            micro_doppler_enabled = True
            blade_hz = blade_rate_hz(propeller_cfg)

    samples: list[SampleResult] = []
    propeller_missing_objects: list[str] = []

    for i, pos in enumerate(positions):
        sample_dir = dataset_dir / f"sample_{i:04d}"
        sample_dir.mkdir(parents=True, exist_ok=True)

        # Rotate propellers (micro-Doppler) before PathSolver
        if propeller_cfg is not None:
            warn = apply_propeller_rotation(scene, propeller_cfg, i)
            if warn:
                if micro_doppler_warning is None:
                    micro_doppler_warning = warn
                # Extract missing object names from the warning
                import re
                found = re.findall(r"'([^']+)'", warn)
                propeller_missing_objects.extend(o for o in found if o not in propeller_missing_objects)

        # Move drone receiver to new position
        try:
            drone_obj = scene.get(drone_rx_id)
            if drone_obj is not None:
                drone_obj.position = pos
        except Exception:
            pass

        # Determine orientation
        if orientation_mode == "velocity_aligned" and i + 1 < len(positions):
            diff = [positions[i + 1][j] - pos[j] for j in range(3)]
            norm = sum(d ** 2 for d in diff) ** 0.5
            orientation = diff if norm == 0 else [d / norm for d in diff]
        else:
            orientation = drone_rx_meta.orientation

        cfg = PathsConfig(
            max_depth=max_depth,
            los=True,
            reflection=True,
            diffraction=False,
            scattering=False,
            max_runtime_seconds=max_runtime_seconds,
            seed=None,
        )

        try:
            paths, _ = run_compute_paths(scene, cfg, max_runtime_seconds)
        except MCPError as e:
            # Log error and continue with empty sample
            artifact_store.save_json(sample_dir / "error.json", {"error": e.message, "code": e.code})
            samples.append(SampleResult(i, pos, orientation, list(drone_rx_meta.velocity or [0, 0, 0]), {}))
            continue

        artifacts: dict[str, str] = {}

        if "cir" in extract_types:
            try:
                r = extract_cir(paths, False, artifact_store, sample_dir)
                cir_src = artifact_store.uri_to_path(r["artifact_uri"])
                cir_dst = sample_dir / "cir.npz"
                if cir_src != cir_dst and cir_src.exists():
                    import shutil
                    shutil.copy2(cir_src, cir_dst)
                artifacts["cir"] = artifact_store.path_to_uri(cir_dst)
            except Exception:
                pass

        if "cfr" in extract_types or "csi" in extract_types:
            try:
                cfr_r = extract_cfr(paths, num_subcarriers, bandwidth_hz, carrier_freq, False,
                                    artifact_store, sample_dir)
                artifacts["cfr"] = cfr_r["artifact_uri"]
            except Exception:
                pass

        if "csi" in extract_types:
            try:
                csi_r = extract_csi(
                    paths, num_subcarriers, bandwidth_hz, carrier_freq,
                    False, "complex", artifact_store, sample_dir, tx_array_shape,
                )
                artifacts["csi"] = csi_r["artifact_uri"]
            except Exception:
                pass

        velocity = list(drone_rx_meta.velocity or [0.0, 0.0, 0.0])

        # Save label.json with all 5 required fields (FR-024)
        label = {
            "position": pos,
            "orientation": orientation,
            "velocity": velocity,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "scene_id": scene_id,
        }
        artifact_store.save_json(sample_dir / "label.json", label)

        samples.append(SampleResult(i, pos, orientation, velocity, artifacts))

    micro_doppler_meta: dict = {
        "enabled": micro_doppler_enabled,
        "propeller_rpm": propeller_rpm,
        "num_blades": num_blades,
        "propeller_ids": list(propeller_ids or []),
        "trajectory_dt_s": trajectory_dt_s,
        "blade_rate_hz": float(blade_hz) if blade_hz is not None else None,
        "aliasing_detected": aliasing_detected,
        "max_safe_rpm": float(max_safe_rpm) if max_safe_rpm is not None else None,
        "missing_objects": propeller_missing_objects,
        "warning": micro_doppler_warning,
    }

    return samples, micro_doppler_meta
