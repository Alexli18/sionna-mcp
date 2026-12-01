from __future__ import annotations

import uuid

from ..limits import check_depth
from ..schemas.errors import make_error
from ..services.artifact_store import artifact_store
from ..services.job_manager import JobEntry, PathsConfig, job_registry
from ..services.scene_manager import MCPError, scene_registry
from ..simulations.compute_paths import run_compute_paths


def compute_paths(
    scene_id: str,
    tx_ids: list[str],
    rx_ids: list[str],
    max_depth: int = 5,
    los: bool = True,
    reflection: bool = True,
    diffraction: bool = False,
    scattering: bool = False,
    max_runtime_seconds: int = 120,
    seed: int | None = None,
) -> dict:
    """Run Sionna RT path computation for the specified TX/RX nodes."""
    if err := check_depth(max_depth):
        return err
    try:
        entry = scene_registry.require(scene_id)

        # Validate IDs
        for tx_id in tx_ids:
            if tx_id not in entry.tx_nodes:
                return make_error("TX_NOT_FOUND", f"Transmitter '{tx_id}' not found in scene '{scene_id}'.")
        for rx_id in rx_ids:
            if rx_id not in entry.rx_nodes:
                return make_error("RX_NOT_FOUND", f"Receiver '{rx_id}' not found in scene '{scene_id}'.")

        cfg = PathsConfig(
            max_depth=max_depth,
            los=los,
            reflection=reflection,
            diffraction=diffraction,
            scattering=scattering,
            max_runtime_seconds=max_runtime_seconds,
            seed=seed,
        )

        paths, elapsed = run_compute_paths(entry.sionna_scene, cfg, max_runtime_seconds)

        # Count paths if available
        num_paths = 0
        try:
            if hasattr(paths, "objects") and hasattr(paths.objects, "__len__"):
                num_paths = len(paths.objects)
            elif hasattr(paths, "tau"):
                t = paths.tau
                if t is not None:
                    num_paths = int(t.shape[-1]) if t.ndim > 0 else 0
        except Exception:
            pass

        job_id = f"rt_job_{uuid.uuid4().hex[:8]}"
        job_dir = artifact_store.job_dir(job_id)

        # Save config + summary
        artifact_store.save_json(
            job_dir / "config.json",
            {
                "scene_id": scene_id,
                "tx_ids": tx_ids,
                "rx_ids": rx_ids,
                "max_depth": max_depth,
                "los": los,
                "reflection": reflection,
                "diffraction": diffraction,
                "scattering": scattering,
                "seed": seed,
            },
        )
        artifact_store.save_json(
            job_dir / "summary.json",
            {"job_id": job_id, "num_paths": num_paths, "runtime_seconds": round(elapsed, 3)},
        )

        job_registry.create(
            job_id,
            JobEntry(
                job_id=job_id,
                scene_id=scene_id,
                tx_ids=tx_ids,
                rx_ids=rx_ids,
                config=cfg,
                num_paths=num_paths,
                runtime_seconds=elapsed,
                sionna_paths=paths,
                artifacts_dir=str(job_dir),
            ),
        )

        return {
            "status": "success",
            "job_id": job_id,
            "scene_id": scene_id,
            "num_paths": num_paths,
            "runtime_seconds": round(elapsed, 3),
            "artifacts_dir": str(job_dir),
        }
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", str(e))
