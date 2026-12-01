from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    scenes_root: Path
    artifacts_root: Path
    max_depth: int
    max_subcarriers: int
    max_trajectory: int
    debug: bool


# Defaults live in the user's home: MCP clients often start the server with an unrelated (or read-only)
# working directory, e.g. "/" for Claude Desktop on macOS.
DEFAULT_HOME = Path.home() / ".sionna-mcp"


def _load() -> Config:
    scenes_root = Path(os.environ.get("SIONNA_SCENES_ROOT", DEFAULT_HOME / "scenes")).expanduser().resolve()
    artifacts_root = Path(os.environ.get("SIONNA_ARTIFACTS_ROOT", DEFAULT_HOME / "artifacts")).expanduser().resolve()
    scenes_root.mkdir(parents=True, exist_ok=True)
    artifacts_root.mkdir(parents=True, exist_ok=True)
    (artifacts_root / "logs").mkdir(exist_ok=True)
    return Config(
        scenes_root=scenes_root,
        artifacts_root=artifacts_root,
        max_depth=int(os.environ.get("SIONNA_MAX_DEPTH", "8")),
        max_subcarriers=int(os.environ.get("SIONNA_MAX_SUBCARRIERS", "4096")),
        max_trajectory=int(os.environ.get("SIONNA_MAX_TRAJECTORY", "1000")),
        debug=os.environ.get("SIONNA_MCP_DEBUG", "0") == "1",
    )


config = _load()
