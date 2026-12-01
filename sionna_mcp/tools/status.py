from __future__ import annotations


def sionna_status() -> dict:
    """Return environment information about Sionna and compute availability."""
    result: dict = {
        "status": "success",
        "sionna_available": False,
        "sionna_version": None,
        "torch_available": False,
        "torch_version": None,
        "cuda_available": False,
        "cuda_device_count": 0,
        "cuda_devices": [],
    }

    try:
        import torch
        result["torch_available"] = True
        result["torch_version"] = torch.__version__
        result["cuda_available"] = torch.cuda.is_available()
        if result["cuda_available"]:
            count = torch.cuda.device_count()
            result["cuda_device_count"] = count
            result["cuda_devices"] = [
                torch.cuda.get_device_name(i) for i in range(count)
            ]
    except ImportError:
        pass

    try:
        from ..services.sionna_runner import _setup_mitsuba_variant
        _setup_mitsuba_variant()      # before the first sionna.rt import, which would lock in Mitsuba's default
        import sionna
        import sionna.rt  # noqa: F401
        result["sionna_available"] = True
        result["sionna_version"] = getattr(sionna, "__version__", "unknown")
        import mitsuba as mi
        result["mitsuba_variant"] = mi.variant()
    except ImportError:
        pass

    return result
