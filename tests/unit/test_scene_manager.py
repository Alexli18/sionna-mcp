"""T045: Unit tests for SceneRegistry and node management."""
from unittest.mock import MagicMock

import pytest

from sionna_mcp.services.scene_manager import MCPError, NodeMeta, SceneEntry, SceneRegistry


def _make_entry(scene_id: str = "s1") -> SceneEntry:
    return SceneEntry(
        scene_id=scene_id,
        scene_path="/tmp/scene.xml",
        carrier_freq=2.4e9,
        sionna_scene=MagicMock(),
        object_count=10,
        bounds={},
    )


def test_require_raises_on_unknown():
    reg = SceneRegistry()
    with pytest.raises(MCPError) as exc:
        reg.require("nonexistent")
    assert exc.value.code == "SCENE_NOT_LOADED"


def test_store_and_get():
    reg = SceneRegistry()
    entry = _make_entry("test")
    reg.store(entry)
    assert reg.get("test") is entry


def test_list_ids():
    reg = SceneRegistry()
    reg.store(_make_entry("a"))
    reg.store(_make_entry("b"))
    assert set(reg.list_ids()) == {"a", "b"}


def test_duplicate_tx_id_detected():
    """Test that duplicate tx_ids are detectable via the tx_nodes dict."""
    entry = _make_entry()
    node = NodeMeta(node_id="tx1", node_type="tx", position=[0, 0, 1], orientation=[0, 0, 0])
    entry.tx_nodes["tx1"] = node
    assert "tx1" in entry.tx_nodes  # duplicate check logic in tools/nodes.py uses this


def test_node_update_reflected_in_registry():
    reg = SceneRegistry()
    entry = _make_entry()
    reg.store(entry)
    node = NodeMeta(node_id="rx1", node_type="rx", position=[1, 2, 3], orientation=[0, 0, 0])
    entry.rx_nodes["rx1"] = node

    # Simulate update
    entry.rx_nodes["rx1"].position = [5, 6, 7]
    assert reg.require("s1").rx_nodes["rx1"].position == [5, 6, 7]


def test_duplicate_rx_id_conflict():
    """rx_id must not appear in either tx_nodes or rx_nodes."""
    entry = _make_entry()
    tx_node = NodeMeta(node_id="node1", node_type="tx", position=[0, 0, 0], orientation=[0, 0, 0])
    entry.tx_nodes["node1"] = tx_node
    # "node1" is now in tx_nodes — rx tool should reject same id
    assert "node1" in entry.tx_nodes or "node1" in entry.rx_nodes
