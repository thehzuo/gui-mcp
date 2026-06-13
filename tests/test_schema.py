from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from web_gui_mcp.design_system.default import default_pack
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.compiler import CompilerOutput, CompilerStrategy
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.model import RendererModelConfig
from web_gui_mcp.schema.tool_io import RenderArtifactInput
from web_gui_mcp.schema.view_tree import ALLOWED_NODE_TYPES, ViewNode, ViewTree

from .conftest import example_paths


def test_v03_examples_validate() -> None:
    for path in example_paths():
        spec = ArtifactSpec.model_validate(json.loads(path.read_text(encoding="utf-8")))
        assert spec.v == "0.3"
        assert spec.sections


def test_unknown_view_node_is_rejected() -> None:
    with pytest.raises(ValidationError):
        ViewTree.model_validate({"root": {"type": "page", "children": [{"type": "raw_html"}]}})


def test_compiler_output_requires_strategy_and_view_tree() -> None:
    output = CompilerOutput.model_validate(
        {
            "strategy": {"layout_intent": "summary-first", "primary_regions": ["hero", "summary"]},
            "view_tree": {
                "root": {
                    "type": "page",
                    "children": [{"type": "hero", "bind": "/"}],
                }
            },
        }
    )
    assert output.strategy.primary_regions == ["hero", "summary"]
    assert output.view_tree.root.type == "page"
    with pytest.raises(ValidationError):
        CompilerOutput.model_validate({"root": {"type": "page"}})
    with pytest.raises(ValidationError):
        CompilerStrategy.model_validate({"layout_intent": "x" * 241})


def test_unsafe_props_are_rejected() -> None:
    with pytest.raises(ValidationError):
        ViewNode.model_validate({"type": "card", "props": {"onclick": "alert(1)"}})
    with pytest.raises(ValidationError):
        ViewNode.model_validate({"type": "card", "props": {"html": "<b>bad</b>"}})


def test_bind_path_validation() -> None:
    ViewNode.model_validate({"type": "summary_strip", "bind": "/sections/0"})
    ViewNode.model_validate({"type": "gallery_index", "bind": "/sections/0"})
    with pytest.raises(ValidationError):
        ViewNode.model_validate({"type": "summary_strip", "bind": "../secrets"})


def test_design_system_selection_and_model_config_validate() -> None:
    selection = DesignSystemSelection(theme="dense_engineering", mode="dark", density="compact")
    assert selection.pack_id == "gui2.default"
    assert RendererModelConfig().provider == "auto"
    assert RendererModelConfig().model == "gpt-5.5"
    assert RendererModelConfig().reasoning_effort == "medium"
    assert RendererModelConfig().max_tokens == 4_000
    RendererModelConfig(provider="ollama", endpoint="http://127.0.0.1:11434")
    RendererModelConfig(provider="openai", openai_base_url="https://api.openai.com/v1")
    with pytest.raises(ValidationError):
        RendererModelConfig(provider="ollama", endpoint="https://api.example.com")
    with pytest.raises(ValidationError):
        RendererModelConfig(provider="openai", openai_base_url="https://api.example.com/v1")
    with pytest.raises(ValidationError):
        RendererModelConfig(provider="disabled")


def test_default_design_system_has_contracts_for_allowed_nodes() -> None:
    pack = default_pack()
    contract_nodes = {component.view_node_type for component in pack.components.values()}
    assert contract_nodes == set(ALLOWED_NODE_TYPES)
    assert "design_variant_grid.default" in pack.artifact_recipes


def test_artifact_spec_rejects_embedded_view_tree() -> None:
    with pytest.raises(ValidationError):
        ArtifactSpec.model_validate(
            {
                "v": "0.3",
                "artifact": "implementation_plan",
                "title": "Invalid",
                "sections": [{"kind": "summary", "items": [{"label": "A", "value": "B"}]}],
                "view_tree": {"root": {"type": "page"}},
            }
        )


def test_render_input_is_studio_only() -> None:
    input_data = RenderArtifactInput(
        spec=ArtifactSpec.model_validate(
            {
                "v": "0.3",
                "artifact": "implementation_plan",
                "title": "Studio",
                "sections": [{"kind": "summary", "items": [{"label": "A", "value": "B"}]}],
            }
        )
    )
    assert input_data.quality == "studio"
    with pytest.raises(ValidationError):
        RenderArtifactInput.model_validate(
            {
                "spec": {
                    "v": "0.3",
                    "artifact": "implementation_plan",
                    "title": "Cheap",
                    "sections": [{"kind": "summary", "items": [{"label": "A", "value": "B"}]}],
                },
                "quality": "cheap",
            }
        )
