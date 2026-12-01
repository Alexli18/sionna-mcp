"""T050: Integration test for compute_paths timeout enforcement (SC-005)."""
import time
from unittest.mock import MagicMock, patch

import pytest

from sionna_mcp.services.job_manager import PathsConfig
from sionna_mcp.services.scene_manager import MCPError
from sionna_mcp.simulations.compute_paths import run_compute_paths


class SlowPathSolver:
    """Mock PathSolver that sleeps to trigger timeout."""
    def __call__(self, **kwargs):
        time.sleep(10)
        return MagicMock()


def _make_mock_srt():
    mock_srt = MagicMock()
    mock_srt.PathSolver.return_value = SlowPathSolver()
    return mock_srt


def test_timeout_raises_mcp_error():
    """compute_paths with 2s timeout must raise RUNTIME_LIMIT_EXCEEDED before 7s (SC-005)."""
    import sionna_mcp.simulations.compute_paths as cp_mod

    scene = MagicMock()
    cfg = PathsConfig(
        max_depth=5, los=True, reflection=True, diffraction=False,
        scattering=False, max_runtime_seconds=2, seed=None,
    )

    with patch.object(cp_mod, "_srt", _make_mock_srt()):
        t0 = time.perf_counter()
        with pytest.raises(MCPError) as exc:
            run_compute_paths(scene, cfg, timeout_s=2)
        elapsed = time.perf_counter() - t0

    assert exc.value.code == "RUNTIME_LIMIT_EXCEEDED"
    assert elapsed < 7.0, f"Timeout response took {elapsed:.1f}s, must be < 7s (SC-005)"


def test_timeout_with_tool_wrapper():
    """Full tool-level timeout: compute_paths tool must return error dict."""
    import sionna_mcp.simulations.compute_paths as cp_mod
    from sionna_mcp.services.scene_manager import NodeMeta, SceneEntry, scene_registry
    from sionna_mcp.tools.ray_tracing import compute_paths as cp_tool

    mock_scene = MagicMock()
    mock_scene.get = MagicMock(return_value=None)
    entry = SceneEntry(
        scene_id="timeout_scene",
        scene_path="/tmp/x.xml",
        carrier_freq=3.5e9,
        sionna_scene=mock_scene,
        object_count=1,
        bounds={},
    )
    entry.tx_nodes["tx0"] = NodeMeta(node_id="tx0", node_type="tx", position=[0, 0, 0], orientation=[0, 0, 0])
    entry.rx_nodes["rx0"] = NodeMeta(node_id="rx0", node_type="rx", position=[1, 0, 0], orientation=[0, 0, 0])
    scene_registry.store(entry)

    with patch.object(cp_mod, "_srt", _make_mock_srt()):
        t0 = time.perf_counter()
        result = cp_tool(
            scene_id="timeout_scene",
            tx_ids=["tx0"],
            rx_ids=["rx0"],
            max_runtime_seconds=2,
        )
        elapsed = time.perf_counter() - t0

    assert result["status"] == "error"
    assert result["error_code"] == "RUNTIME_LIMIT_EXCEEDED"
    assert elapsed < 7.0
