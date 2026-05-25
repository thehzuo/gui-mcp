from __future__ import annotations

from dataclasses import dataclass, field

from web_gui_mcp.compiler.deterministic import deterministic_render_plan
from web_gui_mcp.compiler.model_providers import provider_from_config
from web_gui_mcp.design_system.summary import summarize_design_system
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemPack, DesignSystemSelection
from web_gui_mcp.schema.model import RendererModelConfig
from web_gui_mcp.schema.render_plan import RenderPlan
from web_gui_mcp.schema.tool_io import RenderQuality
from web_gui_mcp.schema.view_tree import ViewTree


@dataclass(frozen=True)
class CompileResult:
    render_plan: RenderPlan
    view_tree: ViewTree
    warnings: list[str] = field(default_factory=list)


def compile_artifact(
    *,
    spec: ArtifactSpec,
    pack: DesignSystemPack,
    selection: DesignSystemSelection,
    quality: RenderQuality = "studio",
    model_config: RendererModelConfig | None = None,
) -> CompileResult:
    render_plan = deterministic_render_plan(spec, pack, selection)
    config = model_config or RendererModelConfig()
    provider = provider_from_config(config)
    tree = provider.generate_view_tree(
        artifact_spec=spec,
        design_system_summary=summarize_design_system(pack, max_tokens=config.max_tokens),
        render_plan=render_plan,
        quality=quality,
    )
    return CompileResult(
        render_plan=render_plan,
        view_tree=tree,
        warnings=[f"Compiled with {config.provider} studio model {config.model}."],
    )
