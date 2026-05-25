from __future__ import annotations

import pytest

from web_gui_mcp.util.json_patch import JsonPatchError, apply_json_patch


def test_json_patch_add_replace_remove() -> None:
    patched = apply_json_patch(
        {"title": "A", "items": [{"value": 1}]},
        [
            {"op": "replace", "path": "/title", "value": "B"},
            {"op": "add", "path": "/items/-", "value": {"value": 2}},
            {"op": "remove", "path": "/items/0"},
        ],
    )
    assert patched == {"title": "B", "items": [{"value": 2}]}


def test_json_patch_rejects_bad_path() -> None:
    with pytest.raises(JsonPatchError):
        apply_json_patch({"title": "A"}, [{"op": "replace", "path": "/missing", "value": "B"}])
