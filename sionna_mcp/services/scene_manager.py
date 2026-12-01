from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class NodeMeta:
    node_id: str
    node_type: str  # "tx" | "rx" | "drone_rx"
    position: list[float]
    orientation: list[float]
    power_dbm: float | None = None
    velocity: list[float] | None = None
    antenna_offset: list[float] | None = None
    sionna_ref: str = ""


@dataclass
class AntennaArrayConfig:
    target: str
    array_type: str
    num_rows: int
    num_cols: int
    vertical_spacing: float
    horizontal_spacing: float
    pattern: str
    polarization: str


@dataclass
class SceneEntry:
    scene_id: str
    scene_path: str
    carrier_freq: float
    sionna_scene: Any  # sionna.rt.Scene
    object_count: int
    bounds: dict
    tx_nodes: dict[str, NodeMeta] = field(default_factory=dict)
    rx_nodes: dict[str, NodeMeta] = field(default_factory=dict)
    tx_array_config: AntennaArrayConfig | None = None
    rx_array_config: AntennaArrayConfig | None = None
    loaded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class SceneRegistry:
    def __init__(self) -> None:
        self._scenes: dict[str, SceneEntry] = {}

    def store(self, entry: SceneEntry) -> None:
        self._scenes[entry.scene_id] = entry

    def get(self, scene_id: str) -> SceneEntry | None:
        return self._scenes.get(scene_id)

    def require(self, scene_id: str) -> SceneEntry:
        entry = self._scenes.get(scene_id)
        if entry is None:
            raise MCPError("SCENE_NOT_LOADED", f"Scene '{scene_id}' is not loaded.")
        return entry

    def list_ids(self) -> list[str]:
        return list(self._scenes.keys())


class MCPError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


scene_registry = SceneRegistry()
