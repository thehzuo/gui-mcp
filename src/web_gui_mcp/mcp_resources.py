from __future__ import annotations

from typing import Any

from web_gui_mcp.design_system.resolver import resolve_design_system
from web_gui_mcp.design_system.store import DesignSystemStore
from web_gui_mcp.render.css import render_css
from web_gui_mcp.render.runtime import render_runtime_js
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.store.memory import MemoryArtifactStore

APP_MIME = "text/html;profile=mcp-app"


def runtime_css_resource(design_store: DesignSystemStore | None = None) -> str:
    design_store = design_store or DesignSystemStore()
    return render_css(resolve_design_system(design_store.get("gui2.default"), DesignSystemSelection()))


def runtime_js_resource() -> str:
    return render_runtime_js()


def artifact_resource_handler(artifact_id: str, store: MemoryArtifactStore) -> str:
    stored = store.get(artifact_id)
    if stored is None:
        raise ValueError(f"Unknown artifact_id: {artifact_id}")
    return stored.html_snapshot


def register_resources(
    mcp: Any,
    artifact_store: MemoryArtifactStore,
    design_store: DesignSystemStore,
) -> None:
    @mcp.resource("ui://gui2/runtime/v0.3.css", mime_type="text/css")
    def runtime_css() -> str:
        return runtime_css_resource(design_store)

    @mcp.resource("ui://gui2/runtime/v0.3.js", mime_type="application/javascript")
    def runtime_js() -> str:
        return runtime_js_resource()

    @mcp.resource("ui://gui2/artifacts/{artifact_id}", mime_type=APP_MIME)
    def artifact_resource(artifact_id: str) -> str:
        return artifact_resource_handler(artifact_id, artifact_store)
