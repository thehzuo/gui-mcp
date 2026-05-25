from __future__ import annotations

import json
from pathlib import Path

from web_gui_mcp.design_system.default import default_pack
from web_gui_mcp.schema.design_system import DesignSystemPack


class DesignSystemStore:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root
        self._packs: dict[str, DesignSystemPack] = {default_pack().id: default_pack()}

    def list(self) -> list[DesignSystemPack]:
        return sorted(self._packs.values(), key=lambda pack: pack.id)

    def get(self, pack_id: str = "gui2.default") -> DesignSystemPack:
        pack = self._packs.get(pack_id)
        if pack is None and self.root is not None:
            pack = self._load_from_disk(pack_id)
        if pack is None:
            raise ValueError(f"Unknown design system pack: {pack_id}")
        return pack

    def add(self, pack: DesignSystemPack) -> None:
        self._packs[pack.id] = pack

    def _load_from_disk(self, pack_id: str) -> DesignSystemPack | None:
        if self.root is None:
            return None
        path = self.root / pack_id / "pack.json"
        if not path.exists():
            return None
        pack = DesignSystemPack.model_validate(json.loads(path.read_text(encoding="utf-8")))
        self._packs[pack.id] = pack
        return pack
