from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RenderPlanBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


LayoutKind = Literal[
    "doc_with_sticky_nav",
    "split_inspector",
    "bento_brief",
    "dashboard_grid",
    "compare_and_decide",
    "timeline_plus_risks",
    "canvas_with_side_panel",
]


class RenderRegion(RenderPlanBaseModel):
    id: str = Field(max_length=64)
    title: str | None = Field(default=None, max_length=120)
    section_ids: list[str] = Field(default_factory=list, max_length=32)
    role: Literal["primary", "secondary", "navigation", "details", "actions"] = "primary"


class SectionEmphasis(RenderPlanBaseModel):
    section_id: str = Field(max_length=64)
    level: Literal["primary", "secondary", "muted"] = "secondary"
    reason: str | None = Field(default=None, max_length=240)


class RenderPlan(RenderPlanBaseModel):
    composition: str | None = Field(default=None, max_length=240)
    layout: LayoutKind = "doc_with_sticky_nav"
    first_screen: list[str] = Field(default_factory=list, max_length=12)
    detail_strategy: Literal["inline", "collapsible", "tabs", "side_panel"] = "collapsible"
    navigation: Literal["none", "sticky_section_index", "tabs"] = "sticky_section_index"
    regions: list[RenderRegion] = Field(default_factory=list, max_length=16)
    emphasis: list[SectionEmphasis] = Field(default_factory=list, max_length=32)
