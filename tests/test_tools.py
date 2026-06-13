from __future__ import annotations

import json
from types import SimpleNamespace

from web_gui_mcp.design_system.store import DesignSystemStore
from web_gui_mcp.mcp_resources import artifact_resource_handler
from web_gui_mcp.mcp_tools import (
    cancel_model_download_handler,
    compile_view_tree_handler,
    download_studio_model_handler,
    export_artifact_handler,
    get_artifact_handler,
    get_artifact_schema_handler,
    get_design_system_summary_handler,
    get_local_model_status_handler,
    list_artifacts_handler,
    list_design_systems_handler,
    list_themes_handler,
    patch_artifact_handler,
    preview_theme_handler,
    recommend_studio_model_handler,
    render_artifact_handler,
    rerender_artifact_handler,
    retheme_artifact_handler,
)
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.tool_io import (
    CancelModelDownloadInput,
    CompileViewTreeInput,
    DownloadStudioModelInput,
    ExportArtifactInput,
    GetArtifactInput,
    GetArtifactSchemaInput,
    GetDesignSystemSummaryInput,
    JsonPatchOp,
    ListArtifactsInput,
    ListThemesInput,
    LocalModelStatusInput,
    PatchArtifactInput,
    PreviewThemeInput,
    RenderArtifactInput,
    RerenderArtifactInput,
    RethemeArtifactInput,
)
from web_gui_mcp.store.memory import MemoryArtifactStore


def _spec() -> ArtifactSpec:
    return ArtifactSpec.model_validate(
        {
            "v": "0.3",
            "artifact": "implementation_plan",
            "title": "Tool Spec",
            "density": "compact",
            "sections": [
                {"kind": "summary", "items": [{"label": "Status", "value": "Draft", "tone": "info"}]}
            ],
        }
    )


def test_render_default_is_compact_resource_response() -> None:
    artifact_store = MemoryArtifactStore()
    design_store = DesignSystemStore()
    output = render_artifact_handler(RenderArtifactInput(spec=_spec(), model="stub"), artifact_store, design_store)
    assert output.html is None
    assert output.resource_uri == f"ui://gui2/artifacts/{output.artifact_id}"
    assert output.lint.ok
    assert output.compiler_strategy is not None
    assert output.design_system.density == "compact"

    html = artifact_resource_handler(output.artifact_id, artifact_store)
    assert "Tool Spec" in html


def test_explicit_design_system_density_wins() -> None:
    artifact_store = MemoryArtifactStore()
    design_store = DesignSystemStore()
    output = render_artifact_handler(
        RenderArtifactInput(
            spec=_spec(),
            design_system=DesignSystemSelection(density="presentation"),
            model="stub",
        ),
        artifact_store,
        design_store,
    )
    assert output.design_system.density == "presentation"


def test_static_html_delivery_is_opt_in() -> None:
    artifact_store = MemoryArtifactStore()
    design_store = DesignSystemStore()
    output = render_artifact_handler(
        RenderArtifactInput(spec=_spec(), delivery="static_html", model="stub"),
        artifact_store,
        design_store,
    )
    assert output.html is not None
    assert output.resource_uri is None


def test_get_list_patch_export_and_rerender() -> None:
    artifact_store = MemoryArtifactStore()
    design_store = DesignSystemStore()
    rendered = render_artifact_handler(RenderArtifactInput(spec=_spec(), model="stub"), artifact_store, design_store)

    listed = list_artifacts_handler(ListArtifactsInput(), artifact_store)
    assert [item.artifact_id for item in listed.artifacts] == [rendered.artifact_id]

    fetched = get_artifact_handler(GetArtifactInput(artifact_id=rendered.artifact_id), artifact_store)
    assert fetched.html is None
    assert fetched.view_tree is not None
    assert fetched.compiler_strategy is not None

    patched = patch_artifact_handler(
        PatchArtifactInput(
            artifact_id=rendered.artifact_id,
            model="stub",
            delta=[JsonPatchOp(op="replace", path="/title", value="Patched Spec")],
        ),
        artifact_store,
        design_store,
    )
    assert patched.revision == 2
    assert artifact_store.get(rendered.artifact_id).spec.title == "Patched Spec"  # type: ignore[union-attr]

    exported = export_artifact_handler(
        ExportArtifactInput(artifact_id=rendered.artifact_id, format="json"),
        artifact_store,
    )
    exported_json = json.loads(exported.content)
    assert exported_json["spec"]["title"] == "Patched Spec"
    assert exported_json["compiler_strategy"]["layout_intent"] == "stub summary-first layout"
    assert exported_json["render_plan"]["composition"] == "stub summary-first layout"

    rerendered = rerender_artifact_handler(
        RerenderArtifactInput(artifact_id=rendered.artifact_id, model="stub"),
        artifact_store,
        design_store,
    )
    assert rerendered.lint.ok
    assert rerendered.compiler_strategy is not None


def test_design_system_and_compiler_tools() -> None:
    design_store = DesignSystemStore()
    assert list_design_systems_handler(design_store).design_systems[0]["id"] == "gui2.default"
    themes = list_themes_handler(ListThemesInput(), design_store)
    assert "dense_engineering" in themes.themes

    summary = get_design_system_summary_handler(GetDesignSystemSummaryInput(), design_store)
    assert "summary_strip" in summary.summary.allowed_nodes
    assert "gallery_index" in summary.summary.component_contracts
    assert "editorial_index" in summary.summary.component_contracts["hero"]["variants"]

    preview = preview_theme_handler(
        PreviewThemeInput(design_system=DesignSystemSelection(theme="dense_engineering")),
        design_store,
    )
    assert "--gui2-color-surface-canvas" in preview.css
    assert "Theme Preview" in preview.html

    compiled = compile_view_tree_handler(
        CompileViewTreeInput(spec=_spec(), model="stub"),
        design_store,
    )
    assert compiled.view_tree.root.props["compiled_by"] == "stub"
    assert compiled.compiler_strategy.layout_intent == "stub summary-first layout"


def test_local_model_tools(monkeypatch) -> None:
    monkeypatch.setattr(
        "web_gui_mcp.mcp_tools.get_ollama_model_status",
        lambda config: SimpleNamespace(
            provider="ollama",
            endpoint="http://127.0.0.1:11434",
            model="qwen2.5-coder:14b",
            reachable=True,
            installed=True,
            available_models=["qwen2.5-coder:14b"],
            message="installed",
        ),
    )
    monkeypatch.setattr(
        "web_gui_mcp.mcp_tools.pull_ollama_model",
        lambda config, model: {"status": "success"},
    )
    status = get_local_model_status_handler(LocalModelStatusInput())
    assert status.model == "qwen2.5-coder:14b"

    recommended = recommend_studio_model_handler()
    assert recommended.default_model == "gpt-5.5"
    assert recommended.recommendations[0].model == "gpt-5.5"
    assert recommended.recommendations[1].pull_command == "ollama pull qwen2.5-coder:14b"

    cancelled = cancel_model_download_handler(CancelModelDownloadInput())
    assert cancelled.status == "not_supported"

    downloaded = download_studio_model_handler(DownloadStudioModelInput(model="qwen2.5-coder:14b"))
    assert downloaded.model == "qwen2.5-coder:14b"
    assert downloaded.ok is True


def test_retheme_artifact_changes_design_system_selection() -> None:
    artifact_store = MemoryArtifactStore()
    design_store = DesignSystemStore()
    rendered = render_artifact_handler(RenderArtifactInput(spec=_spec(), model="stub"), artifact_store, design_store)
    rethemed = retheme_artifact_handler(
        RethemeArtifactInput(
            artifact_id=rendered.artifact_id,
            design_system=DesignSystemSelection(theme="executive_brief", mode="dark"),
        ),
        artifact_store,
        design_store,
    )
    assert rethemed.design_system.theme == "executive_brief"
    assert rethemed.artifact_id == rendered.artifact_id
    assert rethemed.compiler_strategy is not None


def test_schema_tool_returns_v03_schema() -> None:
    schema = get_artifact_schema_handler(GetArtifactSchemaInput())
    assert schema.example_minimal["v"] == "0.3"
    assert "sections" in schema.schema_["properties"]
