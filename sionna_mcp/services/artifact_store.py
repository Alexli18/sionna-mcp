from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from ..config import config
from .scene_manager import MCPError

_SCHEME = "sionna://"


class ArtifactStore:
    def __init__(self) -> None:
        self.root = config.artifacts_root

    def job_dir(self, job_id: str) -> Path:
        d = self.root / "jobs" / job_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def dataset_dir(self, dataset_id: str) -> Path:
        d = self.root / "datasets" / dataset_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def export_dir(self) -> Path:
        d = self.root / "export"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def save_npz(self, path: Path, **arrays: np.ndarray) -> None:
        np.savez_compressed(path, **arrays)

    def save_npy(self, path: Path, arr: np.ndarray) -> None:
        np.save(path, arr)

    def load_npy(self, path: Path) -> np.ndarray:
        return np.load(path, allow_pickle=False)

    def save_json(self, path: Path, data: dict) -> None:
        path.write_text(json.dumps(data, indent=2, default=str))

    def load_json(self, path: Path) -> dict:
        return json.loads(path.read_text())

    def path_to_uri(self, path: Path) -> str:
        rel = path.relative_to(self.root)
        return f"{_SCHEME}artifacts/{rel}"

    def uri_to_path(self, uri: str) -> Path:
        if not uri.startswith(_SCHEME):
            raise MCPError("INVALID_URI", f"URI must start with '{_SCHEME}': {uri}")
        rel = uri[len(_SCHEME):]
        # Strip leading "artifacts/" prefix if present
        if rel.startswith("artifacts/"):
            rel = rel[len("artifacts/"):]
        path = (self.root / rel).resolve()
        # Security: must stay within artifacts root
        try:
            path.relative_to(self.root)
        except ValueError:
            raise MCPError("INVALID_URI", f"URI escapes artifact root: {uri}")
        return path

    def get_artifact_meta(self, uri: str) -> dict:
        path = self.uri_to_path(uri)
        if not path.exists():
            raise MCPError("ARTIFACT_NOT_FOUND", f"Artifact not found: {uri}")
        result: dict = {
            "status": "success",
            "uri": uri,
            "local_path": str(path),
            "size_bytes": path.stat().st_size,
        }
        # Try to load sidecar metadata
        meta_path = path.with_suffix(".meta.json")
        if meta_path.exists():
            meta = self.load_json(meta_path)
            result.update({k: meta.get(k) for k in ("shape", "dtype") if k in meta})
        return result


artifact_store = ArtifactStore()
