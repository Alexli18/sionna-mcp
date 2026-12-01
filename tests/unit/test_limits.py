"""Resource limits from the environment are enforced before any Sionna work (no Sionna needed)."""
from sionna_mcp.config import config
from sionna_mcp.tools.channel import extract_cfr_tool, extract_csi_tool
from sionna_mcp.tools.dataset import run_trajectory
from sionna_mcp.tools.ray_tracing import compute_paths


def test_depth_limit():
    r = compute_paths("no_scene", [], [], max_depth=config.max_depth + 1)
    assert r["error_code"] == "DEPTH_LIMIT_EXCEEDED"
    assert compute_paths("no_scene", [], [], max_depth=-1)["error_code"] == "DEPTH_LIMIT_EXCEEDED"
    assert compute_paths("no_scene", [], [], max_depth=1)["error_code"] == "SCENE_NOT_LOADED"


def test_subcarrier_limit():
    for tool in (extract_cfr_tool, extract_csi_tool):
        assert tool("no_job", num_subcarriers=config.max_subcarriers + 1)["error_code"] == "SUBCARRIER_LIMIT_EXCEEDED"
        assert tool("no_job", num_subcarriers=0)["error_code"] == "SUBCARRIER_LIMIT_EXCEEDED"
        assert tool("no_job", num_subcarriers=8)["error_code"] == "JOB_NOT_FOUND"


def test_trajectory_limit():
    too_long = [[0.0, 0.0, 10.0]] * (config.max_trajectory + 1)
    assert run_trajectory("no_scene", ["tx"], "d", too_long)["error_code"] == "TRAJECTORY_LIMIT_EXCEEDED"
    assert run_trajectory("no_scene", ["tx"], "d", too_long[:2])["error_code"] == "SCENE_NOT_LOADED"
