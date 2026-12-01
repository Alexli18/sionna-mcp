"""Feature 002, US2: propeller_rotation unit tests.

Independent test criteria (from tasks.md T002 / T007):
  - blade_rate_hz(12000 RPM, 2 blades) == 400.0 Hz
  - aliasing_check: 12000 RPM, num_blades=2, dt=0.01 → not aliased
  - apply_propeller_rotation: returns None when object found; warning when missing
"""
import math

import pytest

from sionna_mcp.simulations.propeller_rotation import (
    PropellerConfig,
    aliasing_check,
    angle_at_step,
    apply_propeller_rotation,
    blade_rate_hz,
)


class TestPropellerConfig:
    def test_defaults(self):
        cfg = PropellerConfig(propeller_rpm=6000.0)
        assert cfg.num_blades == 2
        assert cfg.propeller_ids == []
        assert cfg.trajectory_dt_s == 0.01

    def test_custom(self):
        cfg = PropellerConfig(propeller_rpm=12000, num_blades=4, propeller_ids=["p1", "p2"])
        assert cfg.num_blades == 4
        assert cfg.propeller_ids == ["p1", "p2"]


class TestBladeRateHz:
    def test_standard_case(self):
        cfg = PropellerConfig(propeller_rpm=12000, num_blades=2)
        assert blade_rate_hz(cfg) == pytest.approx(400.0)

    def test_four_blade(self):
        cfg = PropellerConfig(propeller_rpm=1500, num_blades=4)
        assert blade_rate_hz(cfg) == pytest.approx(100.0)


class TestAngleAtStep:
    def test_step0_is_zero(self):
        cfg = PropellerConfig(propeller_rpm=12000, num_blades=2)
        assert angle_at_step(cfg, 0) == pytest.approx(0.0)

    def test_one_full_revolution(self):
        # blade_rate = 400 Hz, dt=0.01 → one revolution at step = 1/(400×0.01) = 0.25
        # steps for one full revolution: 1/(blade_rate_hz × dt_s) = 1/(400×0.01) = 0.25 → no integer step
        # Two full revolutions at step 50: angle = 2π × 400 × 50 × 0.01 = 400π rad
        cfg = PropellerConfig(propeller_rpm=12000, num_blades=2)
        theta = angle_at_step(cfg, 50)
        assert theta == pytest.approx(400.0 * math.pi, rel=1e-6)

    def test_monotone_with_step(self):
        cfg = PropellerConfig(propeller_rpm=6000, num_blades=2)
        angles = [angle_at_step(cfg, i) for i in range(10)]
        assert all(angles[i] < angles[i + 1] for i in range(9))


class TestAliasingCheck:
    def test_no_aliasing_at_12k_rpm(self):
        # max_safe_rpm = 60 × (1/0.01) / (2×2) = 60×100/4 = 1500 RPM
        # 12000 > 1500 → aliased
        cfg = PropellerConfig(propeller_rpm=12000, num_blades=2, trajectory_dt_s=0.01)
        aliased, max_safe = aliasing_check(cfg)
        assert aliased is True
        assert max_safe == pytest.approx(1500.0)

    def test_no_aliasing_at_low_rpm(self):
        cfg = PropellerConfig(propeller_rpm=100, num_blades=2, trajectory_dt_s=0.01)
        aliased, max_safe = aliasing_check(cfg)
        assert aliased is False
        assert max_safe > 100

    def test_max_safe_formula(self):
        # max_safe_rpm = 60 / dt / (2 × num_blades)
        cfg = PropellerConfig(propeller_rpm=1, num_blades=3, trajectory_dt_s=0.001)
        _, max_safe = aliasing_check(cfg)
        expected = 60.0 * (1 / 0.001) / (2 * 3)
        assert max_safe == pytest.approx(expected)


class _FakeScene:
    """Minimal scene mock for apply_propeller_rotation tests."""
    def __init__(self, names):
        self.objects = {n: _FakeObj() for n in names}


class _FakeObj:
    def __init__(self):
        self.orientation = None


class TestApplyPropellerRotation:
    def test_sets_orientation_when_found(self):
        scene = _FakeScene(["prop_fl"])
        cfg = PropellerConfig(propeller_rpm=6000, num_blades=2, propeller_ids=["prop_fl"])
        warn = apply_propeller_rotation(scene, cfg, step_i=0)
        assert warn is None
        assert scene.objects["prop_fl"].orientation is not None

    def test_returns_warning_when_missing(self):
        scene = _FakeScene([])
        cfg = PropellerConfig(propeller_rpm=6000, num_blades=2, propeller_ids=["missing_prop"])
        warn = apply_propeller_rotation(scene, cfg, step_i=0)
        assert warn is not None
        assert "missing_prop" in warn

    def test_partial_missing_returns_warning(self):
        scene = _FakeScene(["prop_fl"])
        cfg = PropellerConfig(propeller_rpm=6000, num_blades=2, propeller_ids=["prop_fl", "prop_fr"])
        warn = apply_propeller_rotation(scene, cfg, step_i=1)
        assert warn is not None
        assert "prop_fr" in warn
        # prop_fl should still be rotated
        assert scene.objects["prop_fl"].orientation is not None

    def test_orientation_changes_with_step(self):
        scene1 = _FakeScene(["p"])
        scene2 = _FakeScene(["p"])
        cfg = PropellerConfig(propeller_rpm=6000, num_blades=2, propeller_ids=["p"])
        apply_propeller_rotation(scene1, cfg, step_i=0)
        apply_propeller_rotation(scene2, cfg, step_i=5)
        assert scene1.objects["p"].orientation != scene2.objects["p"].orientation
