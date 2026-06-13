from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.limits import (
    MAX_ACTIONS,
    MAX_BODY_LENGTH,
    MAX_CODE_LENGTH,
    MAX_COLUMNS,
    MAX_ROWS,
    MAX_SECTIONS,
    MAX_SOURCES,
    MAX_TITLE_LENGTH,
)
from web_gui_mcp.schema.render_plan import RenderPlan


class ArtifactBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


Tone = Literal["neutral", "good", "warning", "danger", "info"]
Audience = Literal["self", "team", "executive", "reviewer", "designer", "engineer"]
Density = Literal["compact", "normal", "comfortable", "presentation"]
ArtifactKind = Literal[
    "implementation_plan",
    "code_review_explainer",
    "design_variant_grid",
    "research_report",
    "custom_editor",
    "eval_run_report",
    "agent_trace_explorer",
    "launch_readiness_dashboard",
]


class SummaryItem(ArtifactBaseModel):
    label: str = Field(max_length=80)
    value: str = Field(max_length=240)
    tone: Tone = "neutral"


class SummarySection(ArtifactBaseModel):
    kind: Literal["summary"]
    id: str | None = Field(default=None, max_length=64)
    title: str | None = Field(default=None, max_length=120)
    items: list[SummaryItem] = Field(min_length=1, max_length=16)


class NarrativeSection(ArtifactBaseModel):
    kind: Literal["narrative"]
    id: str | None = Field(default=None, max_length=64)
    title: str | None = Field(default=None, max_length=120)
    body: str = Field(max_length=MAX_BODY_LENGTH)


class CalloutSection(ArtifactBaseModel):
    kind: Literal["callout"]
    id: str | None = Field(default=None, max_length=64)
    title: str | None = Field(default=None, max_length=120)
    body: str = Field(max_length=4_000)
    tone: Tone = "neutral"


class ChecklistItem(ArtifactBaseModel):
    text: str = Field(max_length=300)
    checked: bool = False
    priority: Literal["low", "medium", "high"] = "medium"


class ChecklistSection(ArtifactBaseModel):
    kind: Literal["checklist"]
    id: str | None = Field(default=None, max_length=64)
    title: str = Field(max_length=120)
    items: list[ChecklistItem] = Field(min_length=1, max_length=80)


class TableColumn(ArtifactBaseModel):
    key: str = Field(pattern=r"^[a-zA-Z_][a-zA-Z0-9_\-]*$", max_length=64)
    label: str = Field(max_length=80)


TableValue = str | int | float | bool | None


class TableSection(ArtifactBaseModel):
    kind: Literal["table"]
    id: str | None = Field(default=None, max_length=64)
    title: str = Field(max_length=120)
    columns: list[TableColumn] = Field(min_length=1, max_length=MAX_COLUMNS)
    rows: list[dict[str, TableValue]] = Field(default_factory=list, max_length=MAX_ROWS)


class ComparisonOption(ArtifactBaseModel):
    id: str = Field(max_length=64)
    label: str = Field(max_length=120)
    summary: str | None = Field(default=None, max_length=500)
    attributes: dict[str, str] = Field(default_factory=dict)
    recommendation: Literal["yes", "no", "maybe"] | None = None


class ComparisonSection(ArtifactBaseModel):
    kind: Literal["comparison"]
    id: str | None = Field(default=None, max_length=64)
    title: str = Field(max_length=120)
    options: list[ComparisonOption] = Field(min_length=2, max_length=10)


class MatrixCell(ArtifactBaseModel):
    x: str = Field(max_length=80)
    y: str = Field(max_length=80)
    label: str = Field(max_length=240)
    tone: Tone = "neutral"


class MatrixSection(ArtifactBaseModel):
    kind: Literal["matrix"]
    id: str | None = Field(default=None, max_length=64)
    title: str = Field(max_length=120)
    x_axis: str = Field(max_length=80)
    y_axis: str = Field(max_length=80)
    cells: list[MatrixCell] = Field(min_length=1, max_length=80)


class TimelineEvent(ArtifactBaseModel):
    label: str = Field(max_length=160)
    date: str | None = Field(default=None, max_length=80)
    body: str | None = Field(default=None, max_length=600)
    status: Literal["done", "active", "planned", "blocked"] = "planned"


class TimelineSection(ArtifactBaseModel):
    kind: Literal["timeline"]
    id: str | None = Field(default=None, max_length=64)
    title: str = Field(max_length=120)
    events: list[TimelineEvent] = Field(min_length=1, max_length=40)


class FlowNode(ArtifactBaseModel):
    id: str = Field(max_length=64)
    label: str = Field(max_length=120)
    description: str | None = Field(default=None, max_length=400)


class FlowEdge(ArtifactBaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_: str = Field(alias="from", max_length=64)
    to: str = Field(max_length=64)
    label: str | None = Field(default=None, max_length=120)


class FlowSection(ArtifactBaseModel):
    kind: Literal["flow"]
    id: str | None = Field(default=None, max_length=64)
    title: str = Field(max_length=120)
    nodes: list[FlowNode] = Field(min_length=1, max_length=40)
    edges: list[FlowEdge] = Field(default_factory=list, max_length=80)

    @model_validator(mode="after")
    def validate_edges(self) -> FlowSection:
        ids = {node.id for node in self.nodes}
        for edge in self.edges:
            if edge.from_ not in ids or edge.to not in ids:
                raise ValueError("Flow edges must reference existing node ids.")
        return self


class CodeAnnotation(ArtifactBaseModel):
    line: int = Field(ge=1)
    severity: Literal["info", "warning", "danger"] = "info"
    comment: str = Field(max_length=600)


class CodeSection(ArtifactBaseModel):
    kind: Literal["code"]
    id: str | None = Field(default=None, max_length=64)
    title: str = Field(max_length=120)
    language: str | None = Field(default=None, max_length=40)
    code: str = Field(max_length=MAX_CODE_LENGTH)
    annotations: list[CodeAnnotation] = Field(default_factory=list, max_length=80)


class DiffLine(ArtifactBaseModel):
    type: Literal["context", "add", "remove"]
    old_line: int | None = Field(default=None, ge=1)
    new_line: int | None = Field(default=None, ge=1)
    text: str = Field(max_length=1_000)


class DiffHunk(ArtifactBaseModel):
    header: str | None = Field(default=None, max_length=160)
    lines: list[DiffLine] = Field(min_length=1, max_length=300)


class DiffAnnotation(ArtifactBaseModel):
    line: int | None = Field(default=None, ge=1)
    severity: Literal["info", "warning", "danger"]
    comment: str = Field(max_length=600)


class DiffFile(ArtifactBaseModel):
    path: str = Field(max_length=260)
    hunks: list[DiffHunk] = Field(min_length=1, max_length=20)
    annotations: list[DiffAnnotation] = Field(default_factory=list, max_length=80)


class DiffReviewSection(ArtifactBaseModel):
    kind: Literal["diff_review"]
    id: str | None = Field(default=None, max_length=64)
    title: str = Field(max_length=120)
    files: list[DiffFile] = Field(min_length=1, max_length=30)


class BoardCard(ArtifactBaseModel):
    id: str = Field(max_length=64)
    title: str = Field(max_length=160)
    body: str | None = Field(default=None, max_length=800)
    href: str | None = Field(default=None, max_length=1_000)
    meta: str | None = Field(default=None, max_length=160)
    tone: Tone = "neutral"


class BoardColumn(ArtifactBaseModel):
    id: str = Field(max_length=64)
    title: str = Field(max_length=120)
    description: str | None = Field(default=None, max_length=1_000)
    cards: list[BoardCard] = Field(default_factory=list, max_length=40)


class BoardSection(ArtifactBaseModel):
    kind: Literal["board"]
    id: str | None = Field(default=None, max_length=64)
    title: str = Field(max_length=120)
    columns: list[BoardColumn] = Field(min_length=1, max_length=8)


class ArtifactSource(ArtifactBaseModel):
    id: str | None = Field(default=None, max_length=64)
    title: str = Field(max_length=200)
    url: str | None = Field(default=None, max_length=1_000)
    note: str | None = Field(default=None, max_length=500)


class SourceListSection(ArtifactBaseModel):
    kind: Literal["source_list"]
    id: str | None = Field(default=None, max_length=64)
    title: str | None = Field(default=None, max_length=120)
    sources: list[ArtifactSource] = Field(default_factory=list, max_length=MAX_SOURCES)


ArtifactSection = Annotated[
    SummarySection
    | NarrativeSection
    | CalloutSection
    | ChecklistSection
    | TableSection
    | ComparisonSection
    | MatrixSection
    | TimelineSection
    | FlowSection
    | CodeSection
    | DiffReviewSection
    | BoardSection
    | SourceListSection,
    Field(discriminator="kind"),
]


class CopyAsJsonAction(ArtifactBaseModel):
    kind: Literal["copy_as_json"]
    label: str = Field(max_length=120)
    data_path: str | None = Field(default=None, max_length=200)


class CopyAsMarkdownAction(ArtifactBaseModel):
    kind: Literal["copy_as_markdown"]
    label: str = Field(max_length=120)
    template: str | None = Field(default=None, max_length=4_000)


class CopyAsPromptAction(ArtifactBaseModel):
    kind: Literal["copy_as_prompt"]
    label: str = Field(max_length=120)
    payload: str = Field(max_length=MAX_BODY_LENGTH)


class EmitIntentAction(ArtifactBaseModel):
    kind: Literal["emit_intent"]
    label: str = Field(max_length=120)
    intent: str = Field(max_length=120)
    payload: dict[str, Any] | None = None


ArtifactAction = Annotated[
    CopyAsJsonAction | CopyAsMarkdownAction | CopyAsPromptAction | EmitIntentAction,
    Field(discriminator="kind"),
]


class ArtifactSpec(ArtifactBaseModel):
    v: Literal["0.3"] = "0.3"
    artifact: ArtifactKind
    title: str = Field(min_length=1, max_length=MAX_TITLE_LENGTH)
    subtitle: str | None = Field(default=None, max_length=240)
    audience: Audience = "team"
    density: Density = "normal"
    sections: list[ArtifactSection] = Field(min_length=1, max_length=MAX_SECTIONS)
    actions: list[ArtifactAction] = Field(default_factory=list, max_length=MAX_ACTIONS)
    sources: list[ArtifactSource] = Field(default_factory=list, max_length=MAX_SOURCES)
    render_plan: RenderPlan | None = None
    design_system: DesignSystemSelection | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
