from __future__ import annotations

from ..schemas.errors import make_error
from ..services import sionna_runner
from ..services.scene_manager import AntennaArrayConfig, MCPError, scene_registry


def set_antenna_array(
    scene_id: str,
    target: str,
    array_type: str = "planar",
    num_rows: int = 1,
    num_cols: int = 1,
    vertical_spacing: float = 0.5,
    horizontal_spacing: float = 0.5,
    pattern: str = "iso",
    polarization: str = "V",
) -> dict:
    """Configure a planar antenna array for TX or RX in a loaded scene."""
    _VALID_PATTERNS = {"iso", "dipole", "hw_dipole", "tr38901"}
    if pattern not in _VALID_PATTERNS:
        return make_error("UNSUPPORTED_PATTERN",
                          f"Pattern '{pattern}' is not supported. Choose from {sorted(_VALID_PATTERNS)}.")

    try:
        entry = scene_registry.require(scene_id)
        array_config = AntennaArrayConfig(
            target=target,
            array_type=array_type,
            num_rows=num_rows,
            num_cols=num_cols,
            vertical_spacing=vertical_spacing,
            horizontal_spacing=horizontal_spacing,
            pattern=pattern,
            polarization=polarization,
        )
        arr = sionna_runner.make_planar_array(array_config)
        if target == "tx":
            entry.sionna_scene.tx_array = arr
            entry.tx_array_config = array_config
        else:
            entry.sionna_scene.rx_array = arr
            entry.rx_array_config = array_config

        return {
            "status": "success",
            "scene_id": scene_id,
            "target": target,
            "array_shape": [num_rows, num_cols],
            "pattern": pattern,
            "polarization": polarization,
        }
    except MCPError as e:
        return make_error(e.code, e.message)
    except Exception as e:
        return make_error("SIONNA_INTERNAL_ERROR", str(e))
