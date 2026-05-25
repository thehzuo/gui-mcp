from __future__ import annotations

import pytest
from pydantic import ValidationError

from web_gui_mcp.compiler.local_model import compile_artifact
from web_gui_mcp.design_system.resolver import resolve_design_system
from web_gui_mcp.design_system.store import DesignSystemStore
from web_gui_mcp.render.artifact import render_artifact_to_html
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.model import RendererModelConfig
from web_gui_mcp.schema.view_tree import ViewNode, ViewTree


def test_javascript_urls_are_not_rendered() -> None:
    spec = ArtifactSpec.model_validate(
        {
            "v": "0.3",
            "artifact": "research_report",
            "title": "Sources",
            "sections": [
                {
                    "kind": "source_list",
                    "sources": [{"title": "bad", "url": "javascript:alert(1)"}],
                }
            ],
        }
    )
    store = DesignSystemStore()
    selection = DesignSystemSelection()
    pack = store.get()
    view_tree = ViewTree(
        root=ViewNode(
            type="page",
            children=[
                ViewNode(type="hero", bind="/"),
                ViewNode(
                    type="section",
                    bind="/sections/0",
                    children=[ViewNode(type="source_list", bind="/sections/0")],
                ),
            ],
        )
    )
    html = render_artifact_to_html(spec, view_tree, resolve_design_system(pack, selection)).html
    assert 'href="javascript:alert(1)"' not in html


def test_raw_html_view_node_is_rejected_before_rendering() -> None:
    with pytest.raises(ValidationError):
        ViewTree.model_validate({"root": {"type": "page", "children": [{"type": "card", "props": {"html": "<script>alert(1)</script>"}}]}})


def test_ollama_provider_failure_fails_closed_without_network_requirement() -> None:
    spec = ArtifactSpec.model_validate(
        {
            "v": "0.3",
            "artifact": "implementation_plan",
            "title": "Fallback",
            "sections": [{"kind": "summary", "items": [{"label": "A", "value": "B"}]}],
        }
    )
    store = DesignSystemStore()
    selection = DesignSystemSelection()
    pack = store.get()
    with pytest.raises(RuntimeError):
        compile_artifact(
            spec=spec,
            pack=pack,
            selection=selection,
            model_config=RendererModelConfig(provider="ollama", endpoint="http://127.0.0.1:9"),
        )
