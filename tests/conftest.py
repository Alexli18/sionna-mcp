"""Root conftest: set mitsuba variant BEFORE sionna.rt is imported.

On Jetson (no OptiX), use llvm_ad_mono_polarized so sionna.rt loads its plugins correctly.
"""
import ctypes.util
import os
import sys


def _optix_available() -> bool:
    """Check if OptiX shared library is findable on this system."""
    for lib in ("libnvoptix.so.1", "libnvoptix.so", "nvoptix"):
        if ctypes.util.find_library(lib):
            return True
    # Also check common paths
    for path in ("/usr/lib", "/usr/local/lib", "/usr/lib/x86_64-linux-gnu"):
        if os.path.exists(os.path.join(path, "libnvoptix.so.1")):
            return True
    return False


if "sionna.rt" not in sys.modules and "mitsuba" not in sys.modules:
    try:
        import mitsuba as mi

        if _optix_available():
            mi.set_variant("cuda_ad_mono_polarized")
        else:
            mi.set_variant("llvm_ad_mono_polarized")

        # Import sionna.rt NOW so its mitsuba plugins are registered for this variant
        import sionna.rt  # noqa: F401

    except ImportError:
        pass  # neither mitsuba nor sionna installed — tests will be skipped
