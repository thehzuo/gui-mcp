from __future__ import annotations

from typing import Any

from web_gui_mcp.compiler.local_model import compile_artifact
from web_gui_mcp.compiler.model_providers import (
    ModelCompileError,
    get_ollama_model_status,
    pull_ollama_model,
)
from web_gui_mcp.design_system.resolver import resolve_design_system
from web_gui_mcp.design_system.store import DesignSystemStore
from web_gui_mcp.design_system.summary import summarize_design_system
from web_gui_mcp.lint.artifact import lint_view_tree
from web_gui_mcp.render.artifact import RENDERER_VERSION, render_artifact_to_html
from web_gui_mcp.render.css import render_css
from web_gui_mcp.render.markdown_export import export_markdown
from web_gui_mcp.render.prompt_export import export_prompt
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.model import (
    DEFAULT_OLLAMA_STUDIO_MODEL,
    DEFAULT_OPENAI_STUDIO_MODEL,
    RendererModelConfig,
)
from web_gui_mcp.schema.tool_io import (
    ArtifactListItem,
    CancelModelDownloadInput,
    CancelModelDownloadOutput,
    CompileViewTreeInput,
    CompileViewTreeOutput,
    DownloadStudioModelInput,
    DownloadStudioModelOutput,
    ExportArtifactInput,
    ExportArtifactOutput,
    GetArtifactInput,
    GetArtifactOutput,
    GetArtifactSchemaInput,
    GetArtifactSchemaOutput,
    GetDesignSystemSummaryInput,
    GetDesignSystemSummaryOutput,
    LintViewTreeInput,
    LintViewTreeOutput,
    ListArtifactsInput,
    ListArtifactsOutput,
    ListDesignSystemsOutput,
    ListThemesInput,
    ListThemesOutput,
    LocalModelStatusInput,
    LocalModelStatusOutput,
    PatchArtifactInput,
    PatchArtifactOutput,
    PreviewThemeInput,
    PreviewThemeOutput,
    RecommendStudioModelOutput,
    RenderArtifactInput,
    RenderArtifactOutput,
    RerenderArtifactInput,
    RethemeArtifactInput,
    StudioModelRecommendation,
)
from web_gui_mcp.store.memory import MemoryArtifactStore, StoredArtifact
from web_gui_mcp.util.json_patch import apply_json_patch

RESOURCE_PREFIX = "ui://gui2/artifacts"


def render_artifact_handler(
    input_data: RenderArtifactInput,
    artifact_store: MemoryArtifactStore,
    design_store: DesignSystemStore,
) -> RenderArtifactOutput:
    rendered, stored, lint, warnings = _compile_render_store(
        spec=input_data.spec,
        artifact_store=artifact_store,
        design_store=design_store,
        selection=input_data.design_system or input_data.spec.design_system,
        quality=input_data.quality,
        model=input_data.model,
        renderer_model=input_data.renderer_model,
    )
    return _render_output(
        stored=stored,
        rendered_html=rendered.html,
        delivery=input_data.delivery,
        return_html_to_model=input_data.return_html_to_model,
        lint=lint,
        warnings=warnings,
    )


def get_artifact_handler(input_data: GetArtifactInput, store: MemoryArtifactStore) -> GetArtifactOutput:
    stored = _require_artifact(store, input_data.artifact_id)
    return GetArtifactOutput(
        artifact_id=stored.artifact_id,
        title=stored.spec.title,
        spec=stored.spec,
        render_plan=stored.render_plan,
        compiler_strategy=stored.compiler_strategy,
        view_tree=stored.view_tree,
        design_system=stored.design_system_selection,
        resource_uri=f"{RESOURCE_PREFIX}/{stored.artifact_id}",
        html=stored.html_snapshot if input_data.include_html else None,
        revision=stored.revision,
    )


def patch_artifact_handler(
    input_data: PatchArtifactInput,
    artifact_store: MemoryArtifactStore,
    design_store: DesignSystemStore,
) -> PatchArtifactOutput:
    stored = _require_artifact(artifact_store, input_data.artifact_id)
    patched_payload = apply_json_patch(
        stored.spec.model_dump(mode="json", by_alias=True),
        input_data.delta,
    )
    patched_spec = ArtifactSpec.model_validate(patched_payload)
    rendered, updated, lint, warnings = _compile_render_store(
        spec=patched_spec,
        artifact_store=artifact_store,
        design_store=design_store,
        selection=stored.design_system_selection,
        quality=input_data.quality,
        model=input_data.model,
        renderer_model=input_data.renderer_model,
        artifact_id=stored.artifact_id,
    )
    output = _render_output(
        stored=updated,
        rendered_html=rendered.html,
        delivery=input_data.delivery,
        return_html_to_model=input_data.return_html_to_model,
        lint=lint,
        warnings=warnings,
    )
    return PatchArtifactOutput(**output.model_dump(), revision=updated.revision)


def list_artifacts_handler(input_data: ListArtifactsInput, store: MemoryArtifactStore) -> ListArtifactsOutput:
    return ListArtifactsOutput(
        artifacts=[
            ArtifactListItem(
                artifact_id=item.artifact_id,
                title=item.spec.title,
                artifact=item.spec.artifact,
                design_system_pack_id=item.design_system_pack_id,
                created_at=item.created_at.isoformat(),
                updated_at=item.updated_at.isoformat(),
                revision=item.revision,
            )
            for item in store.list(input_data.limit)
        ]
    )


def export_artifact_handler(input_data: ExportArtifactInput, store: MemoryArtifactStore) -> ExportArtifactOutput:
    stored = _require_artifact(store, input_data.artifact_id)
    if input_data.format == "html":
        content = stored.html_snapshot
    elif input_data.format == "json":
        content = stored.model_dump_json(indent=2, by_alias=True)
    elif input_data.format == "markdown":
        content = export_markdown(stored.spec)
    else:
        content = export_prompt(stored.spec)
    return ExportArtifactOutput(artifact_id=stored.artifact_id, format=input_data.format, content=content)


def get_artifact_schema_handler(input_data: GetArtifactSchemaInput) -> GetArtifactSchemaOutput:
    schema = ArtifactSpec.model_json_schema()
    example = {
        "v": "0.3",
        "artifact": "implementation_plan",
        "title": "Queue Backpressure Plan",
        "audience": "engineer",
        "density": "compact",
        "sections": [
            {
                "kind": "summary",
                "title": "Status",
                "items": [{"label": "Risk", "value": "Medium", "tone": "warning"}],
            },
            {"kind": "checklist", "title": "Done", "items": [{"text": "Renderer tests pass"}]},
        ],
    }
    if input_data.detail == "minimal":
        schema = {
            "type": "object",
            "required": ["artifact", "title", "sections"],
            "properties": {
                "v": {"const": "0.3"},
                "artifact": schema["properties"]["artifact"],
                "title": schema["properties"]["title"],
                "sections": schema["properties"]["sections"],
            },
        }
    return GetArtifactSchemaOutput(
        schema=schema,
        example_minimal=example,
        guidance=[
            "Send compact semantic ArtifactSpec JSON, not HTML.",
            "Studio compilation uses the configured model provider to return validated CompilerOutput JSON.",
            "CompilerOutput contains compact strategy metadata plus the authoritative ViewTree.",
            "RenderPlan is deprecated compatibility metadata derived after ViewTree validation.",
            "The default provider is OpenAI gpt-5.5 with medium reasoning; Ollama remains available for local runs.",
            "The renderer owns HTML, CSS, escaping, and runtime behavior.",
        ],
    )


def compile_view_tree_handler(
    input_data: CompileViewTreeInput,
    design_store: DesignSystemStore,
) -> CompileViewTreeOutput:
    selection = _effective_selection(input_data.spec, input_data.design_system or input_data.spec.design_system)
    renderer_model = _model_config(input_data.model, input_data.renderer_model)
    pack = design_store.get(selection.pack_id)
    result = compile_artifact(
        spec=input_data.spec,
        pack=pack,
        selection=selection,
        quality=input_data.quality,
        model_config=renderer_model,
    )
    return CompileViewTreeOutput(
        view_tree=result.view_tree,
        render_plan=result.render_plan,
        compiler_strategy=result.compiler_strategy,
        design_system=selection,
        warnings=result.warnings,
    )


def lint_view_tree_handler(
    input_data: LintViewTreeInput,
    design_store: DesignSystemStore,
) -> LintViewTreeOutput:
    pack = None
    if input_data.design_system is not None:
        pack = design_store.get(input_data.design_system.pack_id)
    result = lint_view_tree(input_data.view_tree, input_data.spec, pack, input_data.design_system)
    return LintViewTreeOutput(ok=result.ok, issues=result.issues)


def list_design_systems_handler(design_store: DesignSystemStore) -> ListDesignSystemsOutput:
    return ListDesignSystemsOutput(
        design_systems=[
            {"id": pack.id, "name": pack.name, "version": pack.version}
            for pack in design_store.list()
        ]
    )


def get_design_system_summary_handler(
    input_data: GetDesignSystemSummaryInput,
    design_store: DesignSystemStore,
) -> GetDesignSystemSummaryOutput:
    return GetDesignSystemSummaryOutput(
        summary=summarize_design_system(design_store.get(input_data.pack_id), input_data.max_tokens)
    )


def get_local_model_status_handler(input_data: LocalModelStatusInput) -> LocalModelStatusOutput:
    status = get_ollama_model_status(input_data.renderer_model)
    return LocalModelStatusOutput(
        provider=status.provider,
        endpoint=status.endpoint,
        model=status.model,
        reachable=status.reachable,
        installed=status.installed,
        available_models=status.available_models,
        message=status.message,
    )


def recommend_studio_model_handler() -> RecommendStudioModelOutput:
    return RecommendStudioModelOutput(
        recommendations=[
            StudioModelRecommendation(
                model=DEFAULT_OPENAI_STUDIO_MODEL,
                role="default_remote",
                pull_command="OpenAI API model: no local pull required",
                minimum_memory_gb=0,
                notes="Default remote studio compiler for this machine; uses gpt-5.5 with medium reasoning effort.",
            ),
            StudioModelRecommendation(
                model=DEFAULT_OLLAMA_STUDIO_MODEL,
                role="default_local",
                pull_command="ollama pull qwen2.5-coder:14b",
                minimum_memory_gb=16,
                notes="Practical local fallback for this 16GB M2 Pro, but slower than the OpenAI provider here.",
            ),
            StudioModelRecommendation(
                model="qwen3.6:27b",
                role="top_end",
                pull_command="ollama pull qwen3.6:27b",
                minimum_memory_gb=32,
                notes="Higher-quality studio target for larger local machines; likely too tight for 16GB unified memory.",
            ),
            StudioModelRecommendation(
                model="qwen3-coder-next:q4_K_M",
                role="max_quality",
                pull_command="ollama pull qwen3-coder-next:q4_K_M",
                minimum_memory_gb=64,
                notes="Maximum local coding-quality target from the current recommendation set; not practical on this machine.",
            ),
        ]
    )


def download_studio_model_handler(input_data: DownloadStudioModelInput) -> DownloadStudioModelOutput:
    config = input_data.renderer_model or RendererModelConfig(provider="ollama", model=DEFAULT_OLLAMA_STUDIO_MODEL)
    config = config.model_copy(update={"model": input_data.model})
    try:
        result = pull_ollama_model(config, input_data.model)
    except ModelCompileError as exc:
        return DownloadStudioModelOutput(
            model=input_data.model,
            endpoint=config.endpoint,
            ok=False,
            status="error",
            message=str(exc),
        )
    status = str(result.get("status", "pulled"))
    return DownloadStudioModelOutput(
        model=input_data.model,
        endpoint=config.endpoint,
        ok=True,
        status=status,
        message=f"Ollama model {input_data.model!r} is ready: {status}",
    )


def cancel_model_download_handler(input_data: CancelModelDownloadInput) -> CancelModelDownloadOutput:
    return CancelModelDownloadOutput(
        model=input_data.model,
        ok=False,
        status="not_supported",
        message="Ollama pull cancellation is not available for the synchronous MCP download tool.",
    )


def list_themes_handler(input_data: ListThemesInput, design_store: DesignSystemStore) -> ListThemesOutput:
    pack = design_store.get(input_data.pack_id)
    return ListThemesOutput(
        pack_id=pack.id,
        themes=sorted(theme for theme in pack.themes if theme not in {"light", "dark", "compact", "normal", "comfortable", "presentation"}),
        modes=[mode for mode in ["light", "dark"] if mode in pack.themes],
        densities=[density for density in ["compact", "normal", "comfortable", "presentation"] if density in pack.themes],
    )


def preview_theme_handler(input_data: PreviewThemeInput, design_store: DesignSystemStore) -> PreviewThemeOutput:
    pack = design_store.get(input_data.design_system.pack_id)
    resolved = resolve_design_system(pack, input_data.design_system)
    css = render_css(resolved)
    html = (
        '<section class="gui2-shell">'
        '<header class="gui2-hero"><div class="gui2-kicker"><span class="gui2-badge">preview</span></div>'
        "<h1>Theme Preview</h1><p>Resolved design tokens applied to GUI2 artifact components.</p></header>"
        '<div class="gui2-summary-strip"><article class="gui2-card gui2-tone-info"><div class="gui2-label">Theme</div>'
        f'<div class="gui2-value">{input_data.design_system.theme}</div></article></div></section>'
    )
    return PreviewThemeOutput(
        design_system=input_data.design_system,
        css=css,
        html=f"<!doctype html><html><head><style>{css}</style></head><body>{html}</body></html>",
        resolved=resolved,
    )


def retheme_artifact_handler(
    input_data: RethemeArtifactInput,
    artifact_store: MemoryArtifactStore,
    design_store: DesignSystemStore,
) -> RenderArtifactOutput:
    stored = _require_artifact(artifact_store, input_data.artifact_id)
    if stored.view_tree is None:
        raise ValueError(f"Artifact has no stored ViewTree: {input_data.artifact_id}")
    pack = design_store.get(input_data.design_system.pack_id)
    resolved = resolve_design_system(pack, input_data.design_system)
    rendered = render_artifact_to_html(stored.spec, stored.view_tree, resolved)
    lint = lint_view_tree(stored.view_tree, stored.spec, pack, input_data.design_system)
    updated = artifact_store.replace(
        stored.artifact_id,
        spec=stored.spec,
        render_plan=stored.render_plan,
        compiler_strategy=stored.compiler_strategy,
        view_tree=stored.view_tree,
        design_system_selection=input_data.design_system,
        design_system_pack_id=pack.id,
        design_system_pack_version=pack.version,
        renderer_version=RENDERER_VERSION,
        html_snapshot=rendered.html,
        lint_result=lint,
        metadata=stored.metadata,
    )
    return _render_output(
        stored=updated,
        rendered_html=rendered.html,
        delivery=input_data.delivery,
        return_html_to_model=input_data.return_html_to_model,
        lint=lint,
        warnings=rendered.warnings,
    )


def rerender_artifact_handler(
    input_data: RerenderArtifactInput,
    artifact_store: MemoryArtifactStore,
    design_store: DesignSystemStore,
) -> RenderArtifactOutput:
    stored = _require_artifact(artifact_store, input_data.artifact_id)
    rendered, updated, lint, warnings = _compile_render_store(
        spec=stored.spec,
        artifact_store=artifact_store,
        design_store=design_store,
        selection=input_data.design_system or stored.design_system_selection,
        quality=input_data.quality,
        model=input_data.model,
        renderer_model=input_data.renderer_model,
        artifact_id=stored.artifact_id,
    )
    return _render_output(
        stored=updated,
        rendered_html=rendered.html,
        delivery=input_data.delivery,
        return_html_to_model=input_data.return_html_to_model,
        lint=lint,
        warnings=warnings,
    )


def register_tools(
    mcp: Any,
    artifact_store: MemoryArtifactStore,
    design_store: DesignSystemStore,
) -> None:
    @mcp.tool()
    def render_artifact(input: RenderArtifactInput) -> RenderArtifactOutput:
        return render_artifact_handler(input, artifact_store, design_store)

    @mcp.tool()
    def get_artifact(input: GetArtifactInput) -> GetArtifactOutput:
        return get_artifact_handler(input, artifact_store)

    @mcp.tool()
    def patch_artifact(input: PatchArtifactInput) -> PatchArtifactOutput:
        return patch_artifact_handler(input, artifact_store, design_store)

    @mcp.tool()
    def list_artifacts(input: ListArtifactsInput) -> ListArtifactsOutput:
        return list_artifacts_handler(input, artifact_store)

    @mcp.tool()
    def export_artifact(input: ExportArtifactInput) -> ExportArtifactOutput:
        return export_artifact_handler(input, artifact_store)

    @mcp.tool()
    def get_artifact_schema(input: GetArtifactSchemaInput) -> GetArtifactSchemaOutput:
        return get_artifact_schema_handler(input)

    @mcp.tool()
    def compile_view_tree(input: CompileViewTreeInput) -> CompileViewTreeOutput:
        return compile_view_tree_handler(input, design_store)

    @mcp.tool()
    def lint_view_tree(input: LintViewTreeInput) -> LintViewTreeOutput:
        return lint_view_tree_handler(input, design_store)

    @mcp.tool()
    def list_design_systems() -> ListDesignSystemsOutput:
        return list_design_systems_handler(design_store)

    @mcp.tool()
    def get_design_system_summary(input: GetDesignSystemSummaryInput) -> GetDesignSystemSummaryOutput:
        return get_design_system_summary_handler(input, design_store)

    @mcp.tool()
    def get_local_model_status(input: LocalModelStatusInput) -> LocalModelStatusOutput:
        return get_local_model_status_handler(input)

    @mcp.tool()
    def recommend_studio_model() -> RecommendStudioModelOutput:
        return recommend_studio_model_handler()

    @mcp.tool()
    def download_studio_model(input: DownloadStudioModelInput) -> DownloadStudioModelOutput:
        return download_studio_model_handler(input)

    @mcp.tool()
    def cancel_model_download(input: CancelModelDownloadInput) -> CancelModelDownloadOutput:
        return cancel_model_download_handler(input)

    @mcp.tool()
    def list_themes(input: ListThemesInput) -> ListThemesOutput:
        return list_themes_handler(input, design_store)

    @mcp.tool()
    def preview_theme(input: PreviewThemeInput) -> PreviewThemeOutput:
        return preview_theme_handler(input, design_store)

    @mcp.tool()
    def retheme_artifact(input: RethemeArtifactInput) -> RenderArtifactOutput:
        return retheme_artifact_handler(input, artifact_store, design_store)

    @mcp.tool()
    def rerender_artifact(input: RerenderArtifactInput) -> RenderArtifactOutput:
        return rerender_artifact_handler(input, artifact_store, design_store)


def _compile_render_store(
    *,
    spec: ArtifactSpec,
    artifact_store: MemoryArtifactStore,
    design_store: DesignSystemStore,
    selection: DesignSystemSelection | None,
    quality: str,
    model: str,
    renderer_model: RendererModelConfig | None = None,
    artifact_id: str | None = None,
) -> tuple[Any, StoredArtifact, Any, list[str]]:
    selection = _effective_selection(spec, selection)
    renderer_model = _model_config(model, renderer_model)
    pack = design_store.get(selection.pack_id)
    compiled = compile_artifact(
        spec=spec,
        pack=pack,
        selection=selection,
        quality=quality,  # type: ignore[arg-type]
        model_config=renderer_model,
    )
    lint = lint_view_tree(compiled.view_tree, spec, pack, selection)
    if not lint.ok:
        messages = "; ".join(issue.message for issue in lint.issues if issue.severity == "error")
        raise ValueError(f"Invalid ViewTree: {messages}")
    resolved = resolve_design_system(pack, selection)
    rendered = render_artifact_to_html(spec, compiled.view_tree, resolved)
    stored = artifact_store.save(
        spec=spec,
        render_plan=compiled.render_plan,
        compiler_strategy=compiled.compiler_strategy,
        view_tree=compiled.view_tree,
        design_system_selection=selection,
        design_system_pack_id=pack.id,
        design_system_pack_version=pack.version,
        renderer_version=RENDERER_VERSION,
        html_snapshot=rendered.html,
        lint_result=lint,
        metadata={},
        artifact_id=artifact_id,
    )
    return rendered, stored, lint, [*compiled.warnings, *rendered.warnings]


def _render_output(
    *,
    stored: StoredArtifact,
    rendered_html: str,
    delivery: str,
    return_html_to_model: bool,
    lint: Any,
    warnings: list[str],
) -> RenderArtifactOutput:
    resource_uri = f"{RESOURCE_PREFIX}/{stored.artifact_id}" if delivery == "mcp_app_resource" else None
    html = rendered_html if delivery == "static_html" or return_html_to_model else None
    return RenderArtifactOutput(
        artifact_id=stored.artifact_id,
        delivery=delivery,  # type: ignore[arg-type]
        title=stored.spec.title,
        resource_uri=resource_uri,
        html=html,
        byte_size=len(rendered_html.encode("utf-8")),
        render_plan=stored.render_plan,
        compiler_strategy=stored.compiler_strategy,
        design_system=stored.design_system_selection,
        lint=lint,
        warnings=warnings,
    )


def _effective_selection(
    spec: ArtifactSpec,
    selection: DesignSystemSelection | None,
) -> DesignSystemSelection:
    if selection is not None:
        return selection
    return DesignSystemSelection(density=spec.density)


def _require_artifact(store: MemoryArtifactStore, artifact_id: str) -> StoredArtifact:
    stored = store.get(artifact_id)
    if stored is None:
        raise ValueError(f"Unknown artifact_id: {artifact_id}")
    return stored


def _model_config(model: str, renderer_model: RendererModelConfig | None) -> RendererModelConfig:
    config = renderer_model or RendererModelConfig()
    if model != "auto":
        if model == "ollama" and config.model == DEFAULT_OPENAI_STUDIO_MODEL:
            return config.model_copy(update={"provider": model, "model": DEFAULT_OLLAMA_STUDIO_MODEL})
        if model == "openai" and config.model == DEFAULT_OLLAMA_STUDIO_MODEL:
            return config.model_copy(update={"provider": model, "model": DEFAULT_OPENAI_STUDIO_MODEL})
        return config.model_copy(update={"provider": model})
    return config
