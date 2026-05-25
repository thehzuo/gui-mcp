from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from web_gui_mcp.store.memory import MemoryArtifactStore, StoredArtifact


class FilesystemArtifactStore(MemoryArtifactStore):
    def __init__(self, root: Path) -> None:
        super().__init__()
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self._load_existing()

    def save(self, **kwargs: Any) -> StoredArtifact:
        stored = super().save(**kwargs)
        self._persist(stored)
        return stored

    def replace(self, artifact_id: str, **kwargs: Any) -> StoredArtifact:
        stored = super().replace(artifact_id, **kwargs)
        self._persist(stored)
        return stored

    def _persist(self, stored: StoredArtifact) -> None:
        json_path = self.root / f"{stored.artifact_id}.json"
        html_path = self.root / f"{stored.artifact_id}.html"
        json_path.write_text(
            stored.model_dump_json(indent=2, by_alias=True),
            encoding="utf-8",
        )
        html_path.write_text(stored.html_snapshot, encoding="utf-8")

    def _load_existing(self) -> None:
        for path in self.root.glob("art_*.json"):
            try:
                stored = StoredArtifact.model_validate(json.loads(path.read_text(encoding="utf-8")))
            except (ValueError, OSError, json.JSONDecodeError):
                continue
            self._artifacts[stored.artifact_id] = stored
