from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

from .scene_manager import MCPError

if TYPE_CHECKING:
    from ..services.scene_manager import AntennaArrayConfig


def optix_available() -> bool:
    """True if the NVIDIA OptiX library can be found (needed for ray tracing on the CUDA backend)."""
    import ctypes.util
    import os

    if os.environ.get("DRJIT_LIBOPTIX_PATH") and os.path.exists(os.environ["DRJIT_LIBOPTIX_PATH"]):
        return True
    if any(ctypes.util.find_library(n) for n in ("nvoptix", "libnvoptix.so.1")):
        return True
    return any(os.path.exists(os.path.join(d, "libnvoptix.so.1"))
               for d in ("/usr/lib", "/usr/local/lib", "/usr/lib/x86_64-linux-gnu", "/usr/lib/wsl/lib"))


def choose_variant() -> str:
    """Mitsuba variant: SIONNA_MCP_VARIANT if set, CUDA when OptiX is there, else the LLVM CPU backend.

    CUDA without OptiX (NVIDIA Jetson, some containers) imports fine but cannot load a scene, so CUDA alone is not
    enough to choose it.
    """
    import os

    forced = os.environ.get("SIONNA_MCP_VARIANT")
    if forced:
        return forced
    return "cuda_ad_mono_polarized" if optix_available() else "llvm_ad_mono_polarized"


def _setup_mitsuba_variant() -> None:
    """Set the Mitsuba variant before sionna.rt is imported; no-op if one is already set."""
    import sys
    if "sionna.rt" in sys.modules:
        return  # variant already locked in by sionna.rt import
    try:
        import mitsuba as mi
        if mi.variant() is None:
            try:
                mi.set_variant(choose_variant())
            except Exception:
                mi.set_variant("llvm_ad_mono_polarized")
    except Exception:
        pass


def _check_finite(vec: list[float], name: str) -> None:
    for v in vec:
        if not math.isfinite(v):
            raise MCPError("INVALID_POSITION", f"{name} contains NaN or Inf: {vec}")


def to_point3f(vec: list[float]) -> list[float]:
    _check_finite(vec, "position")
    return [float(vec[0]), float(vec[1]), float(vec[2])]


def make_transmitter(name: str, position: list[float], orientation: list[float], power_dbm: float) -> Any:
    try:
        import sionna.rt as srt  # noqa: F401
    except ImportError as e:
        raise MCPError("SIONNA_NOT_AVAILABLE", str(e))
    _setup_mitsuba_variant()
    _check_finite(position, f"transmitter '{name}' position")
    _check_finite(orientation, f"transmitter '{name}' orientation")
    import sionna.rt as srt
    tx = srt.Transmitter(name=name, position=position, orientation=orientation)
    tx.power_dbm = power_dbm
    return tx


def make_receiver(name: str, position: list[float], orientation: list[float]) -> Any:
    try:
        import sionna.rt as srt  # noqa: F401
    except ImportError as e:
        raise MCPError("SIONNA_NOT_AVAILABLE", str(e))
    _setup_mitsuba_variant()
    _check_finite(position, f"receiver '{name}' position")
    _check_finite(orientation, f"receiver '{name}' orientation")
    import sionna.rt as srt
    return srt.Receiver(name=name, position=position, orientation=orientation)


def make_planar_array(config: AntennaArrayConfig) -> Any:
    try:
        import sionna.rt as srt
    except ImportError as e:
        raise MCPError("SIONNA_NOT_AVAILABLE", str(e))
    _setup_mitsuba_variant()
    pattern = config.pattern  # pass pattern name as-is; Sionna handles "iso", "dipole", etc.
    try:
        return srt.PlanarArray(
            num_rows=config.num_rows,
            num_cols=config.num_cols,
            vertical_spacing=config.vertical_spacing,
            horizontal_spacing=config.horizontal_spacing,
            pattern=pattern,
            polarization=config.polarization,
        )
    except Exception as e:
        raise MCPError("SIONNA_INTERNAL_ERROR", f"PlanarArray creation failed: {e}")
