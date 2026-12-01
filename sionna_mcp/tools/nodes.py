from __future__ import annotations

from ..schemas.errors import make_error
from ..services import sionna_runner
from ..services.scene_manager import MCPError, NodeMeta, scene_registry


def add_transmitter(
    scene_id: str,
    tx_id: str,
    position: list[float],
    orientation: list[float] | None = None,
    power_dbm: float = 0.0,
) -> dict:
    """Add a transmitter to a loaded scene."""
    if orientation is None:
        orientation = [0.0, 0.0, 0.0]
    try:
        entry = scene_registry.require(scene_id)
        if tx_id in entry.tx_nodes:
            return make_error("DUPLICATE_TX_ID", f"Transmitter '{tx_id}' already exists in scene '{scene_id}'.")
        tx = sionna_runner.make_transmitter(tx_id, position, orientation, power_dbm)
        entry.sionna_scene.add(tx)
        entry.tx_nodes[tx_id] = NodeMeta(
            node_id=tx_id,
            node_type="tx",
            position=list(position),
            orientation=list(orientation),
            power_dbm=power_dbm,
        )
        return {"status": "success", "tx_id": tx_id, "scene_id": scene_id, "position": position}
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", str(e))


def add_receiver(
    scene_id: str,
    rx_id: str,
    position: list[float],
    orientation: list[float] | None = None,
) -> dict:
    """Add a receiver to a loaded scene."""
    if orientation is None:
        orientation = [0.0, 0.0, 0.0]
    try:
        entry = scene_registry.require(scene_id)
        if rx_id in entry.tx_nodes or rx_id in entry.rx_nodes:
            return make_error("DUPLICATE_RX_ID", f"Node ID '{rx_id}' already exists in scene '{scene_id}'.")
        rx = sionna_runner.make_receiver(rx_id, position, orientation)
        entry.sionna_scene.add(rx)
        entry.rx_nodes[rx_id] = NodeMeta(
            node_id=rx_id,
            node_type="rx",
            position=list(position),
            orientation=list(orientation),
        )
        return {"status": "success", "rx_id": rx_id, "scene_id": scene_id, "position": position}
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", str(e))


def add_drone_receiver(
    scene_id: str,
    drone_id: str,
    position: list[float],
    orientation: list[float] | None = None,
    velocity: list[float] | None = None,
    antenna_offset: list[float] | None = None,
) -> dict:
    """Add a drone receiver (a receiver with velocity and antenna offset metadata)."""
    if orientation is None:
        orientation = [0.0, 0.0, 0.0]
    if velocity is None:
        velocity = [0.0, 0.0, 0.0]
    if antenna_offset is None:
        antenna_offset = [0.0, 0.0, 0.0]

    rx_id = f"{drone_id}_rx"
    try:
        entry = scene_registry.require(scene_id)
        if drone_id in entry.rx_nodes or rx_id in entry.rx_nodes:
            return make_error("DUPLICATE_RX_ID", f"Drone '{drone_id}' already exists in scene '{scene_id}'.")
        rx = sionna_runner.make_receiver(rx_id, position, orientation)
        entry.sionna_scene.add(rx)
        entry.rx_nodes[rx_id] = NodeMeta(
            node_id=rx_id,
            node_type="drone_rx",
            position=list(position),
            orientation=list(orientation),
            velocity=list(velocity),
            antenna_offset=list(antenna_offset),
        )
        return {
            "status": "success",
            "drone_id": drone_id,
            "rx_id": rx_id,
            "scene_id": scene_id,
            "position": position,
        }
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", str(e))


def update_node_pose(
    scene_id: str,
    node_id: str,
    position: list[float] | None = None,
    orientation: list[float] | None = None,
    node_type: str = "receiver",
) -> dict:
    """Update the position and/or orientation of an existing TX or RX node."""
    try:
        entry = scene_registry.require(scene_id)

        # Find the node
        meta = entry.tx_nodes.get(node_id) or entry.rx_nodes.get(node_id)
        if meta is None:
            return make_error("NODE_NOT_FOUND", f"Node '{node_id}' not found in scene '{scene_id}'.")

        # Update sionna object
        sionna_obj = entry.sionna_scene.get(node_id)
        if sionna_obj is None:
            return make_error("NODE_NOT_FOUND", f"Sionna object '{node_id}' not found in scene.")

        if position is not None:
            sionna_runner._check_finite(position, "position")
            sionna_obj.position = position
            meta.position = list(position)

        if orientation is not None:
            sionna_runner._check_finite(orientation, "orientation")
            sionna_obj.orientation = orientation
            meta.orientation = list(orientation)

        return {
            "status": "success",
            "node_id": node_id,
            "position": meta.position,
            "orientation": meta.orientation,
        }
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", str(e))
