from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.compiler import CompilerStrategy
from web_gui_mcp.schema.design_system import (
    DesignSystemSelection,
    DesignSystemSummary,
    ResolvedDesignSystem,
)
from web_gui_mcp.schema.lint import LintResult
from web_gui_mcp.schema.model import (
    DEFAULT_OLLAMA_STUDIO_MODEL,
    DEFAULT_OPENAI_STUDIO_MODEL,
    RendererModelConfig,
)
from web_gui_mcp.schema.render_plan import RenderPlan
from web_gui_mcp.schema.view_tree import ViewTree

DeliveryMode = Literal["mcp_app_resource", "artifact_id_only", "static_html"]
RenderQuality = Literal["studio"]
ModelProviderName = Literal["auto", "stub", "ollama", "openai"]
ExportFormat = Literal["html", "json", "markdown", "prompt"]


class ToolBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, serialize_by_alias=True)


class RenderArtifactInput(ToolBaseModel):
    spec: ArtifactSpec
    delivery: DeliveryMode = "mcp_app_resource"
    quality: RenderQuality = "studio"
    design_system: DesignSystemSelection | None = None
    model: ModelProviderName = "auto"
    renderer_model: RendererModelConfig | None = None
    return_html_to_model: bool = False


class RenderArtifactOutput(ToolBaseModel):
    artifact_id: str
    delivery: DeliveryMode
    title: str
    resource_uri: str | None = None
    html: str | None = None
    byte_size: int
    render_plan: RenderPlan | None = None
    compiler_strategy: CompilerStrategy | None = None
    design_system: DesignSystemSelection
    lint: LintResult
    warnings: list[str] = Field(default_factory=list)


class RenderedArtifact(ToolBaseModel):
    artifact_id: str
    html: str
    byte_size: int
    warnings: list[str] = Field(default_factory=list)


class GetArtifactInput(ToolBaseModel):
    artifact_id: str
    include_html: bool = False


class GetArtifactOutput(ToolBaseModel):
    artifact_id: str
    title: str
    spec: ArtifactSpec
    render_plan: RenderPlan | None
    compiler_strategy: CompilerStrategy | None = None
    view_tree: ViewTree | None
    design_system: DesignSystemSelection
    resource_uri: str
    html: str | None = None
    revision: int


class JsonPatchOp(ToolBaseModel):
    op: Literal["add", "replace", "remove"]
    path: str
    value: Any | None = None


class PatchArtifactInput(ToolBaseModel):
    artifact_id: str
    delta: list[JsonPatchOp]
    delivery: DeliveryMode = "mcp_app_resource"
    quality: RenderQuality = "studio"
    model: ModelProviderName = "auto"
    renderer_model: RendererModelConfig | None = None
    return_html_to_model: bool = False


class PatchArtifactOutput(RenderArtifactOutput):
    revision: int


class ListArtifactsInput(ToolBaseModel):
    limit: int = Field(default=20, ge=1, le=100)


class ArtifactListItem(ToolBaseModel):
    artifact_id: str
    title: str
    artifact: str
    design_system_pack_id: str
    created_at: str
    updated_at: str
    revision: int


class ListArtifactsOutput(ToolBaseModel):
    artifacts: list[ArtifactListItem]


class ExportArtifactInput(ToolBaseModel):
    artifact_id: str
    format: ExportFormat


class ExportArtifactOutput(ToolBaseModel):
    artifact_id: str
    format: ExportFormat
    content: str


class GetArtifactSchemaInput(ToolBaseModel):
    detail: Literal["minimal", "full"] = "minimal"


class GetArtifactSchemaOutput(ToolBaseModel):
    schema_: dict[str, Any] = Field(alias="schema")
    example_minimal: dict[str, Any]
    guidance: list[str]


class CompileViewTreeInput(ToolBaseModel):
    spec: ArtifactSpec
    quality: RenderQuality = "studio"
    design_system: DesignSystemSelection | None = None
    model: ModelProviderName = "auto"
    renderer_model: RendererModelConfig | None = None


class CompileViewTreeOutput(ToolBaseModel):
    view_tree: ViewTree
    render_plan: RenderPlan
    compiler_strategy: CompilerStrategy
    design_system: DesignSystemSelection
    warnings: list[str] = Field(default_factory=list)


class LintViewTreeInput(ToolBaseModel):
    view_tree: ViewTree
    spec: ArtifactSpec | None = None
    design_system: DesignSystemSelection | None = None


class LintViewTreeOutput(LintResult):
    pass


class ListDesignSystemsOutput(ToolBaseModel):
    design_systems: list[dict[str, str]]


class GetDesignSystemSummaryInput(ToolBaseModel):
    pack_id: str = "gui2.default"
    query: str | None = None
    max_tokens: int = Field(default=1200, ge=200, le=8000)


class GetDesignSystemSummaryOutput(ToolBaseModel):
    summary: DesignSystemSummary


class LocalModelStatusInput(ToolBaseModel):
    renderer_model: RendererModelConfig | None = None


class LocalModelStatusOutput(ToolBaseModel):
    provider: str
    endpoint: str
    model: str
    reachable: bool
    installed: bool
    available_models: list[str] = Field(default_factory=list)
    message: str


class StudioModelRecommendation(ToolBaseModel):
    model: str
    role: Literal["default_remote", "default_local", "top_end", "max_quality"]
    pull_command: str
    minimum_memory_gb: int
    notes: str


class RecommendStudioModelOutput(ToolBaseModel):
    default_model: str = DEFAULT_OPENAI_STUDIO_MODEL
    recommendations: list[StudioModelRecommendation]


class DownloadStudioModelInput(ToolBaseModel):
    model: str = Field(default=DEFAULT_OLLAMA_STUDIO_MODEL, max_length=120)
    renderer_model: RendererModelConfig | None = None


class DownloadStudioModelOutput(ToolBaseModel):
    model: str
    endpoint: str
    ok: bool
    status: str
    message: str


class CancelModelDownloadInput(ToolBaseModel):
    model: str = Field(default=DEFAULT_OLLAMA_STUDIO_MODEL, max_length=120)


class CancelModelDownloadOutput(ToolBaseModel):
    model: str
    ok: bool
    status: str
    message: str


class ListThemesInput(ToolBaseModel):
    pack_id: str = "gui2.default"


class ListThemesOutput(ToolBaseModel):
    pack_id: str
    themes: list[str]
    modes: list[str]
    densities: list[str]


class PreviewThemeInput(ToolBaseModel):
    design_system: DesignSystemSelection = Field(default_factory=DesignSystemSelection)


class PreviewThemeOutput(ToolBaseModel):
    design_system: DesignSystemSelection
    css: str
    html: str
    resolved: ResolvedDesignSystem


class RethemeArtifactInput(ToolBaseModel):
    artifact_id: str
    design_system: DesignSystemSelection
    delivery: DeliveryMode = "mcp_app_resource"
    return_html_to_model: bool = False


class RerenderArtifactInput(ToolBaseModel):
    artifact_id: str
    design_system: DesignSystemSelection | None = None
    quality: RenderQuality = "studio"
    model: ModelProviderName = "auto"
    renderer_model: RendererModelConfig | None = None
    delivery: DeliveryMode = "mcp_app_resource"
    return_html_to_model: bool = False
