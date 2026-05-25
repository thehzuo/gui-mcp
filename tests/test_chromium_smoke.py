from __future__ import annotations

import json

from web_gui_mcp.compiler.local_model import compile_artifact
from web_gui_mcp.design_system.resolver import resolve_design_system
from web_gui_mcp.design_system.store import DesignSystemStore
from web_gui_mcp.render.artifact import render_artifact_to_html
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.model import RendererModelConfig

from .conftest import example_paths


def test_html_smoke_contains_required_browser_primitives() -> None:
    spec = ArtifactSpec.model_validate(json.loads(example_paths()[0].read_text(encoding="utf-8")))
    design_store = DesignSystemStore()
    selection = spec.design_system or DesignSystemSelection(density=spec.density)
    pack = design_store.get(selection.pack_id)
    compiled = compile_artifact(
        spec=spec,
        pack=pack,
        selection=selection,
        model_config=RendererModelConfig(provider="stub"),
    )
    html = render_artifact_to_html(spec, compiled.view_tree, resolve_design_system(pack, selection)).html
    assert '<meta name="viewport"' in html
    assert "Content-Security-Policy" in html
    assert "artifact-state" in html
