from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from typing import Any

from ..services.job_manager import PathsConfig
from ..services.scene_manager import MCPError
from ..services.sionna_runner import _setup_mitsuba_variant

# Lazy module reference — allows patching in tests via
# unittest.mock.patch("sionna_mcp.simulations.compute_paths._srt", ...)
_srt: Any = None


def _get_srt() -> Any:
    global _srt
    if _srt is None:
        try:
            _setup_mitsuba_variant()
            import sionna.rt as srt
            _srt = srt
        except ImportError as e:
            raise MCPError("SIONNA_NOT_AVAILABLE", str(e))
    return _srt


def _new_drjit_scope() -> None:
    """Reset DrJIT scope after receiving a Paths object from a worker thread.

    DrJIT's JIT compiler tracks computation scopes per-thread. When a Paths object
    is created in a worker thread and then used in the main thread, the scope IDs
    are out of order. Calling new_scope() in the receiving thread resets this.
    """
    try:
        import drjit as dr
        import mitsuba as mi
        variant = mi.variant() or ""
        backend = dr.JitBackend.LLVM if "llvm" in variant else dr.JitBackend.CUDA
        dr.detail.new_scope(backend)
    except Exception:
        pass


def run_compute_paths(scene: Any, config: PathsConfig, timeout_s: int) -> tuple[Any, float]:
    """Run Sionna PathSolver in a worker thread with timeout.

    Returns (Paths, elapsed_seconds). The Paths object has its lazy tensors
    pre-evaluated in the worker thread so it can be safely used in the caller's thread.
    """
    srt = _get_srt()

    def _solve() -> Any:
        solver = srt.PathSolver()
        paths = solver(
            scene=scene,
            max_depth=config.max_depth,
            los=config.los,
            specular_reflection=config.reflection,
            diffuse_reflection=config.scattering,
            diffraction=config.diffraction,
            seed=config.seed if config.seed is not None else 42,
        )
        # Force evaluate lazy DrJIT tensors in this thread before handing off
        try:
            import drjit as dr
            dr.eval(paths.tau)
        except Exception:
            pass
        return paths

    t0 = time.perf_counter()
    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(_solve)
    try:
        paths = future.result(timeout=timeout_s)
    except FutureTimeoutError:
        executor.shutdown(wait=False)
        raise MCPError(
            "RUNTIME_LIMIT_EXCEEDED",
            f"Path computation exceeded {timeout_s}s runtime limit.",
        )
    except MCPError:
        executor.shutdown(wait=False)
        raise
    except Exception as e:
        executor.shutdown(wait=False)
        raise MCPError("SIONNA_INTERNAL_ERROR", f"PathSolver failed: {e}")
    else:
        executor.shutdown(wait=False)

    elapsed = time.perf_counter() - t0

    # Reset DrJIT scope so caller can use paths object safely
    _new_drjit_scope()

    return paths, elapsed
