"""Feature 002, US1: inject_noise unit tests.

Independent test criteria (from tasks.md):
  - snr_db=20, phase_jitter_deg=5, seed=42 → snr_db_achieved within ±1 dB of 20
  - snr_db="inf", phase_jitter_deg=0 → output numerically identical to input
  - schema: snr_db="-inf" → INVALID_NOISE_PARAMS
  - schema: phase_jitter_deg<0 → INVALID_NOISE_PARAMS
  - NoiseConfig importable with all required fields
"""
import math

import numpy as np
import pytest

from sionna_mcp.schemas.noise import InjectNoiseInput, NoiseConfig
from sionna_mcp.simulations.inject_noise import _inject_single, _measure_snr

# ── Schema tests (T001) ───────────────────────────────────────────────────────

class TestNoiseConfig:
    def test_importable_with_required_fields(self):
        cfg = NoiseConfig(snr_db=20.0, snr_db_achieved=19.8, input_uri="sionna://a", output_uri="sionna://b")
        assert cfg.snr_db == 20.0
        assert cfg.phase_jitter_deg == 0.0
        assert cfg.seed is None
        assert cfg.created_at != ""

    def test_optional_fields_default(self):
        cfg = NoiseConfig(snr_db=10.0, snr_db_achieved=10.0)
        assert cfg.input_uri == ""
        assert cfg.output_uri == ""


class TestInjectNoiseInputSchema:
    def test_inf_string_converts_to_math_inf(self):
        inp = InjectNoiseInput(artifact_uri="sionna://x/csi.npy", snr_db="inf")
        assert math.isinf(inp.snr_db) and inp.snr_db > 0

    def test_negative_inf_rejected(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            InjectNoiseInput(artifact_uri="sionna://x/csi.npy", snr_db="-inf")

    def test_bad_string_rejected(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            InjectNoiseInput(artifact_uri="sionna://x/csi.npy", snr_db="twenty")

    def test_negative_jitter_rejected(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            InjectNoiseInput(artifact_uri="sionna://x/csi.npy", snr_db=20, phase_jitter_deg=-1.0)

    def test_numeric_snr_accepted(self):
        inp = InjectNoiseInput(artifact_uri="sionna://x/csi.npy", snr_db=20.0)
        assert inp.snr_db == 20.0


# ── Core math tests (T004) ────────────────────────────────────────────────────

def _make_csi(shape=(64, 16), seed=0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)).astype(np.complex64)


class TestInjectSingle:
    def test_snr_within_1db(self):
        """Primary requirement: achieved SNR within ±1 dB of requested."""
        csi = _make_csi()
        rng = np.random.default_rng(42)
        noisy, snr_ach = _inject_single(csi, snr_db=20.0, jitter_deg=5.0, rng=rng)
        assert abs(snr_ach - 20.0) <= 1.0, f"SNR {snr_ach:.2f} dB, expected 20 ±1 dB"

    def test_passthrough_when_inf_snr_zero_jitter(self):
        """snr_db=inf + jitter_deg=0 → output identical to input."""
        csi = _make_csi()
        rng = np.random.default_rng(0)
        noisy, snr_ach = _inject_single(csi, snr_db=math.inf, jitter_deg=0.0, rng=rng)
        assert math.isinf(snr_ach)
        np.testing.assert_array_equal(noisy, csi)

    def test_output_is_complex64(self):
        csi = _make_csi()
        rng = np.random.default_rng(1)
        noisy, _ = _inject_single(csi, snr_db=15.0, jitter_deg=2.0, rng=rng)
        assert noisy.dtype == np.complex64

    def test_no_nan_or_inf_in_output(self):
        csi = _make_csi()
        rng = np.random.default_rng(2)
        noisy, _ = _inject_single(csi, snr_db=10.0, jitter_deg=10.0, rng=rng)
        assert not np.any(np.isnan(noisy))
        assert not np.any(np.isinf(noisy))

    def test_output_shape_preserved(self):
        shape = (128, 32)
        csi = _make_csi(shape)
        rng = np.random.default_rng(3)
        noisy, _ = _inject_single(csi, snr_db=25.0, jitter_deg=0.0, rng=rng)
        assert noisy.shape == shape

    def test_snr_achieved_varies_with_seed(self):
        csi = _make_csi()
        _, snr1 = _inject_single(csi, 20.0, 0.0, np.random.default_rng(1))
        _, snr2 = _inject_single(csi, 20.0, 0.0, np.random.default_rng(2))
        # Different seeds → different noise realisation (likely different achieved SNR)
        # Both must still be within 1 dB
        assert abs(snr1 - 20.0) <= 1.0
        assert abs(snr2 - 20.0) <= 1.0


class TestMeasureSnr:
    def test_zero_noise_returns_inf(self):
        csi = _make_csi()
        zeros = np.zeros_like(csi)
        assert math.isinf(_measure_snr(csi, zeros))

    def test_finite_noise_returns_finite(self):
        csi = _make_csi()
        noise = _make_csi(seed=99) * 0.1
        snr = _measure_snr(csi, noise)
        assert math.isfinite(snr)
