"""T044: Unit tests for ArtifactStore URI/path round-trip, escaping, save/load."""
import os
from pathlib import Path

import numpy as np
import pytest

from sionna_mcp.services.scene_manager import MCPError


def make_store(tmp_root: Path):
    """Create an ArtifactStore with a custom root for testing."""
    os.environ["SIONNA_ARTIFACTS_ROOT"] = str(tmp_root)
    os.environ["SIONNA_SCENES_ROOT"] = str(tmp_root / "scenes")
    # Re-import to get fresh config + store
    import importlib

    import sionna_mcp.config as cfg_mod
    importlib.reload(cfg_mod)
    import sionna_mcp.services.artifact_store as store_mod
    importlib.reload(store_mod)
    return store_mod.ArtifactStore()


def test_uri_path_roundtrip(tmp_path):
    store = make_store(tmp_path)
    job_dir = store.job_dir("test_job")
    test_file = job_dir / "csi.npy"
    arr = np.array([1.0, 2.0, 3.0])
    store.save_npy(test_file, arr)

    uri = store.path_to_uri(test_file)
    assert uri.startswith("sionna://")

    recovered_path = store.uri_to_path(uri)
    assert recovered_path.resolve() == test_file.resolve()


def test_path_traversal_blocked(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(MCPError) as exc:
        store.uri_to_path("sionna://../../etc/passwd")
    assert exc.value.code == "INVALID_URI"


def test_double_dot_in_uri_blocked(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(MCPError):
        store.uri_to_path("sionna://artifacts/../../../etc/shadow")


def test_save_load_npz_roundtrip(tmp_path):
    store = make_store(tmp_path)
    job_dir = store.job_dir("npz_test")
    data = {"a": np.array([1, 2, 3], dtype=np.float32), "b": np.zeros((4, 4), dtype=np.complex64)}
    path = job_dir / "data.npz"
    store.save_npz(path, **data)

    loaded = np.load(str(path))
    np.testing.assert_array_equal(loaded["a"], data["a"])
    np.testing.assert_array_equal(loaded["b"], data["b"])


def test_save_load_json(tmp_path):
    store = make_store(tmp_path)
    job_dir = store.job_dir("json_test")
    payload = {"key": "value", "num": 42}
    path = job_dir / "meta.json"
    store.save_json(path, payload)
    loaded = store.load_json(path)
    assert loaded == payload


def test_invalid_scheme_rejected(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(MCPError) as exc:
        store.uri_to_path("file:///etc/passwd")
    assert exc.value.code == "INVALID_URI"
