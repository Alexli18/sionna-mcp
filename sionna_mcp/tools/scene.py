from __future__ import annotations

from datetime import datetime, timezone

from ..config import config
from ..schemas.errors import make_error
from ..schemas.scene import InspectSceneOutput, LoadSceneOutput
from ..services.scene_manager import MCPError, SceneEntry, scene_registry
from ..simulations import _validate_scene_path

_BUILTIN_SCENES = {
    "etoile", "munich", "florence", "san_francisco",
    "simple_street_canyon", "simple_street_canyon_with_cars",
    "simple_reflector", "double_reflector", "triple_reflector",
    "simple_wedge", "floor_wall", "box", "low_poly_car",
}


def _resolve_scene_path(scene_path: str, srt: object) -> str:
    """Return a file-system path for scene_path.

    Accepts:
      - ``builtin:<name>``  — any Sionna built-in scene (e.g. ``builtin:etoile``)
      - bare name without extension — treated as a built-in alias (e.g. ``etoile``)
      - relative / absolute path — resolved against SIONNA_SCENES_ROOT
    """
    if scene_path.startswith("builtin:"):
        name = scene_path[len("builtin:"):]
    elif scene_path in _BUILTIN_SCENES:
        name = scene_path
    else:
        name = None

    if name is not None:
        builtin = getattr(getattr(srt, "scene", None), name, None)
        if builtin is None:
            raise MCPError("SCENE_NOT_LOADED", f"Unknown built-in scene: '{name}'")
        return str(builtin)

    resolved = _validate_scene_path(scene_path, config.scenes_root)
    return str(resolved)


def load_scene(scene_path: str, scene_id: str, carrier_frequency_hz: float) -> dict:
    """Load a Sionna RT scene from disk or a built-in scene name.

    ``scene_path`` accepts:
    - ``"builtin:etoile"`` — Sionna built-in scene by name
    - ``"etoile"`` — shorthand alias for built-in scenes
    - ``"urban.xml"`` — XML file relative to SIONNA_SCENES_ROOT
    """
    from ..services.sionna_runner import _setup_mitsuba_variant
    _setup_mitsuba_variant()
    try:
        import sionna.rt as srt
    except ImportError as e:
        return make_error("SIONNA_NOT_AVAILABLE", str(e))

    try:
        path_str = _resolve_scene_path(scene_path, srt)
    except MCPError as e:
        return make_error(e.code, e.message)

    try:
        scene = srt.load_scene(path_str)
        scene.frequency = carrier_frequency_hz
        # Default arrays (one isotropic, vertically polarized antenna) so ray tracing works without
        # set_antenna_array; that tool replaces them.
        default_array = dict(num_rows=1, num_cols=1, vertical_spacing=0.5, horizontal_spacing=0.5,
                             pattern="iso", polarization="V")
        scene.tx_array = srt.PlanarArray(**default_array)
        scene.rx_array = srt.PlanarArray(**default_array)

        # Extract object count and bounds
        objects = list(scene.objects.values()) if hasattr(scene, "objects") else []
        object_count = len(objects)
        # Attempt to get scene bounds
        bounds: dict = {}
        if hasattr(scene, "bbox"):
            bb = scene.bbox
            if bb is not None:
                bounds = {
                    "min": [float(bb.min[0]), float(bb.min[1]), float(bb.min[2])],
                    "max": [float(bb.max[0]), float(bb.max[1]), float(bb.max[2])],
                }

        loaded_at = datetime.now(timezone.utc).isoformat()
        entry = SceneEntry(
            scene_id=scene_id,
            scene_path=path_str,
            carrier_freq=carrier_frequency_hz,
            sionna_scene=scene,
            object_count=object_count,
            bounds=bounds,
            loaded_at=datetime.now(timezone.utc),
        )
        scene_registry.store(entry)

        return LoadSceneOutput(
            scene_id=scene_id,
            object_count=object_count,
            bounds=bounds,
            carrier_frequency_hz=carrier_frequency_hz,
            loaded_at=loaded_at,
        ).model_dump()

    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", f"Failed to load scene: {e}")


def inspect_scene(scene_id: str) -> dict:
    """Return full metadata for a loaded scene."""
    try:
        entry = scene_registry.require(scene_id)
    except MCPError as e:
        return make_error(e.code, e.message)

    def node_to_dict(n: object) -> dict:
        return {
            "node_id": n.node_id,  # type: ignore[attr-defined]
            "node_type": n.node_type,  # type: ignore[attr-defined]
            "position": n.position,  # type: ignore[attr-defined]
            "orientation": n.orientation,  # type: ignore[attr-defined]
            "power_dbm": n.power_dbm,  # type: ignore[attr-defined]
            "velocity": n.velocity,  # type: ignore[attr-defined]
        }

    def array_to_dict(a: object) -> dict | None:
        if a is None:
            return None
        return {
            "target": a.target,  # type: ignore[attr-defined]
            "array_type": a.array_type,  # type: ignore[attr-defined]
            "num_rows": a.num_rows,  # type: ignore[attr-defined]
            "num_cols": a.num_cols,  # type: ignore[attr-defined]
            "pattern": a.pattern,  # type: ignore[attr-defined]
            "polarization": a.polarization,  # type: ignore[attr-defined]
        }

    return InspectSceneOutput(
        scene_id=entry.scene_id,
        scene_path=entry.scene_path,
        carrier_frequency_hz=entry.carrier_freq,
        object_count=entry.object_count,
        bounds=entry.bounds,
        tx_nodes=[node_to_dict(n) for n in entry.tx_nodes.values()],
        rx_nodes=[node_to_dict(n) for n in entry.rx_nodes.values()],
        tx_array=array_to_dict(entry.tx_array_config),
        rx_array=array_to_dict(entry.rx_array_config),
        loaded_at=entry.loaded_at.isoformat(),
    ).model_dump()
