from __future__ import annotations

import math

import numpy as np

from ..schemas.errors import make_error
from ..schemas.noise import InjectNoiseInput, InjectNoiseOutput
from ..services.artifact_store import ArtifactStore
from ..services.scene_manager import MCPError
from ..simulations.inject_noise import inject_noise_batch, inject_noise_file


def inject_noise(
    artifact_uri: str,
    snr_db,
    phase_jitter_deg: float = 0.0,
    seed: int | None = None,
) -> dict:
    """Add AWGN and/or phase jitter to a CSI artifact for sim-to-real transfer."""
    try:
        inp = InjectNoiseInput(
            artifact_uri=artifact_uri,
            snr_db=snr_db,
            phase_jitter_deg=phase_jitter_deg,
            seed=seed,
        )
    except Exception as e:
        return make_error("INVALID_NOISE_PARAMS", str(e))

    store = ArtifactStore()

    try:
        in_path = store.uri_to_path(inp.artifact_uri)
    except MCPError as e:
        return make_error(e.code, e.message)

    rng = np.random.default_rng(inp.seed)

    try:
        # Directory mode: batch over sample_*/csi.npy
        if in_path.is_dir():
            result = inject_noise_batch(
                in_path, inp.snr_db, inp.phase_jitter_deg, inp.seed, store,
            )
            out_uri = store.path_to_uri(in_path)  # same dir, new files within
            return InjectNoiseOutput(
                artifact_uri=out_uri,
                snr_db_requested=inp.snr_db,
                snr_db_achieved=result["snr_db_achieved"],
                phase_jitter_deg=inp.phase_jitter_deg,
                input_shape=result["input_shape"],
                num_samples=result["num_samples"],
            ).model_dump()

        # Single file mode
        if not str(in_path).endswith(".npy"):
            return make_error("INVALID_URI", "artifact_uri must point to a .npy file or dataset directory")

        out_path = in_path.parent / "csi_noisy.npy"
        shape, snr_achieved = inject_noise_file(
            in_path, out_path, inp.snr_db, inp.phase_jitter_deg, rng, store,
        )

        # Save noise_config.json alongside
        store.save_json(out_path.with_suffix("").with_name("noise_config.json"), {
            "snr_db_requested": inp.snr_db if not math.isinf(inp.snr_db) else "inf",
            "snr_db_achieved": snr_achieved if not math.isinf(snr_achieved) else "inf",
            "phase_jitter_deg": inp.phase_jitter_deg,
            "seed": inp.seed,
            "input_uri": artifact_uri,
        })

        return InjectNoiseOutput(
            artifact_uri=store.path_to_uri(out_path),
            snr_db_requested=inp.snr_db,
            snr_db_achieved=snr_achieved,
            phase_jitter_deg=inp.phase_jitter_deg,
            input_shape=shape,
            num_samples=1,
        ).model_dump()

    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", str(e))
