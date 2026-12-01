from __future__ import annotations

from pathlib import Path

from ..services.scene_manager import MCPError


def _validate_scene_path(scene_path: str, scenes_root: Path) -> Path:
    """Resolve scene_path relative to scenes_root; reject path traversal."""
    candidate = Path(scene_path)
    if candidate.is_absolute():
        resolved = candidate.resolve()
    else:
        resolved = (scenes_root / scene_path).resolve()

    try:
        resolved.relative_to(scenes_root.resolve())
    except ValueError:
        raise MCPError(
            "PATH_TRAVERSAL_DENIED",
            f"Scene path '{scene_path}' escapes the allowed scenes directory.",
        )
    return resolved
