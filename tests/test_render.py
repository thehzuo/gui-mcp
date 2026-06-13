from __future__ import annotations

import json

from web_gui_mcp.compiler.local_model import compile_artifact
from web_gui_mcp.design_system.resolver import resolve_design_system
from web_gui_mcp.design_system.store import DesignSystemStore
from web_gui_mcp.render.artifact import render_artifact_to_html
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.model import RendererModelConfig
from web_gui_mcp.schema.view_tree import ViewNode, ViewTree

from .conftest import example_paths


def test_all_v03_examples_render_complete_html() -> None:
    store = DesignSystemStore()
    for path in example_paths():
        spec = ArtifactSpec.model_validate(json.loads(path.read_text(encoding="utf-8")))
        selection = spec.design_system or DesignSystemSelection(density=spec.density)
        pack = store.get(selection.pack_id)
        compiled = compile_artifact(
            spec=spec,
            pack=pack,
            selection=selection,
            model_config=RendererModelConfig(provider="stub"),
        )
        rendered = render_artifact_to_html(spec, compiled.view_tree, resolve_design_system(pack, selection))
        assert rendered.html.startswith("<!doctype html>")
        assert "<main class=\"gui2-shell\"" in rendered.html
        assert f"<title>{spec.title}</title>" in rendered.html
        assert rendered.byte_size == len(rendered.html.encode("utf-8"))


def test_json_state_prevents_script_breakout_and_text_is_escaped() -> None:
    spec = ArtifactSpec.model_validate(
        {
            "v": "0.3",
            "artifact": "research_report",
            "title": "</script><script>alert(1)</script>",
            "sections": [
                {
                    "kind": "narrative",
                    "title": "Attack",
                    "body": "<img src=x onerror=alert(1)>",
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
                    children=[ViewNode(type="panel", bind="/sections/0")],
                ),
            ],
        )
    )
    html = render_artifact_to_html(spec, view_tree, resolve_design_system(pack, selection)).html
    assert "</script><script>alert(1)</script>" not in html
    assert "\\u003c/script\\u003e\\u003cscript\\u003ealert(1)\\u003c/script\\u003e" in html
    assert "&lt;img src=x onerror=alert(1)&gt;" in html
    assert "onerror=alert(1)>" not in html


def test_runtime_is_deterministic_and_not_model_provided() -> None:
    spec = ArtifactSpec.model_validate(
        {
            "v": "0.3",
            "artifact": "implementation_plan",
            "title": "Runtime",
            "sections": [{"kind": "summary", "items": [{"label": "A", "value": "B"}]}],
            "actions": [{"kind": "copy_as_json", "label": "Copy JSON"}],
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
                    type="action_bar",
                    children=[ViewNode(type="copy_as_json", bind="/actions/0")],
                ),
            ],
        )
    )
    html = render_artifact_to_html(spec, view_tree, resolve_design_system(pack, selection)).html
    assert "document.addEventListener" in html
    assert "eval(" not in html
    assert "new Function" not in html


def test_hero_renders_artifact_identity_even_with_weak_model_bind() -> None:
    spec = ArtifactSpec.model_validate(
        {
            "v": "0.3",
            "artifact": "implementation_plan",
            "title": "Actual Artifact Title",
            "subtitle": "Actual artifact subtitle",
            "sections": [{"kind": "summary", "items": [{"label": "A", "value": "B"}]}],
        }
    )
    store = DesignSystemStore()
    selection = DesignSystemSelection()
    pack = store.get()
    weak_model_tree = ViewTree(root=ViewNode(type="page", children=[ViewNode(type="hero", bind="/sections/0")]))

    html = render_artifact_to_html(spec, weak_model_tree, resolve_design_system(pack, selection)).html

    assert "<h1>Actual Artifact Title</h1>" in html
    assert "Actual artifact subtitle" in html
    assert "<h1>Summary</h1>" not in html


def test_renderer_generates_section_ids_and_side_nav_links() -> None:
    spec = ArtifactSpec.model_validate(
        {
            "v": "0.3",
            "artifact": "implementation_plan",
            "title": "Navigable Plan",
            "sections": [
                {"kind": "summary", "title": "Status", "items": [{"label": "A", "value": "B"}]},
                {"kind": "checklist", "title": "Acceptance", "items": [{"text": "Done"}]},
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
                    type="split",
                    children=[
                        ViewNode(type="side_nav"),
                        ViewNode(
                            type="stack",
                            children=[
                                ViewNode(
                                    type="section",
                                    bind="/sections/0",
                                    children=[ViewNode(type="summary_strip", bind="/sections/0")],
                                ),
                                ViewNode(
                                    type="section",
                                    bind="/sections/1",
                                    children=[ViewNode(type="checklist", bind="/sections/1")],
                                ),
                            ],
                        ),
                    ],
                ),
            ],
        )
    )

    html = render_artifact_to_html(spec, view_tree, resolve_design_system(pack, selection)).html

    assert 'href="#section-1-status"' in html
    assert 'id="section-1-status"' in html
    assert 'href="#section-2-acceptance"' in html
    assert 'id="section-2-acceptance"' in html


def test_gallery_index_renders_editorial_library_cards() -> None:
    spec = ArtifactSpec.model_validate(
        {
            "v": "0.3",
            "artifact": "design_variant_grid",
            "title": "HTML Artifact Library",
            "subtitle": "Reference gallery",
            "audience": "designer",
            "density": "compact",
            "sections": [
                {
                    "kind": "board",
                    "title": "Library",
                    "columns": [
                        {
                            "id": "planning",
                            "title": "Exploration & Planning",
                            "description": "Artifacts that make options visible.",
                            "cards": [
                                {
                                    "id": "approaches",
                                    "title": "Three code approaches",
                                    "body": "Side-by-side comparison with trade-offs.",
                                    "href": "01-exploration-code-approaches.html",
                                    "meta": "01-exploration-code-approaches.html",
                                    "tone": "warning",
                                }
                            ],
                        }
                    ],
                }
            ],
        }
    )
    store = DesignSystemStore()
    selection = DesignSystemSelection(theme="editorial_gallery", density="compact")
    pack = store.get()
    view_tree = ViewTree(
        root=ViewNode(
            type="page",
            props={"layout": "editorial_index"},
            children=[
                ViewNode(type="hero", bind="/", props={"variant": "editorial_index", "figure": "md_html"}),
                ViewNode(type="section_nav_chips", bind="/sections/0"),
                ViewNode(type="gallery_index", bind="/sections/0"),
            ],
        )
    )

    html = render_artifact_to_html(spec, view_tree, resolve_design_system(pack, selection)).html

    assert "gui2-hero-figure" in html
    assert 'href="#gallery-planning"' in html
    assert 'id="gallery-planning"' in html
    assert 'href="01-exploration-code-approaches.html"' in html
    assert "Three code approaches" in html
