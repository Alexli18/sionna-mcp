"""T047: Integration test for sionna_status tool."""
from sionna_mcp.tools.status import sionna_status


def test_sionna_status_keys_present():
    result = sionna_status()
    assert "status" in result
    assert "sionna_available" in result
    assert "torch_available" in result
    assert "cuda_available" in result
    assert "cuda_device_count" in result
    assert "cuda_devices" in result
    assert isinstance(result["cuda_devices"], list)


def test_sionna_status_returns_success():
    result = sionna_status()
    assert result["status"] == "success"


def test_sionna_available_is_bool():
    result = sionna_status()
    assert isinstance(result["sionna_available"], bool)


def test_sionna_status_cuda_count_non_negative():
    result = sionna_status()
    assert result["cuda_device_count"] >= 0


def test_ray_tracing_without_set_antenna_array(tmp_path, monkeypatch):
    """The documented minimal flow works: no set_antenna_array call needed."""
    from sionna_mcp.tools.channel import extract_csi_tool
    from sionna_mcp.tools.nodes import add_receiver, add_transmitter
    from sionna_mcp.tools.ray_tracing import compute_paths
    from sionna_mcp.tools.scene import load_scene

    assert load_scene("builtin:simple_street_canyon", "minimal", 3.5e9)["status"] == "success"
    add_transmitter("minimal", "tx", [-20.0, 0.0, 10.0])
    add_receiver("minimal", "rx", [20.0, 0.0, 1.5])
    job = compute_paths("minimal", ["tx"], ["rx"], max_depth=3, seed=1)
    assert job["status"] == "success", job
    csi = extract_csi_tool(job["job_id"], num_subcarriers=16)
    assert csi["status"] == "success", csi
