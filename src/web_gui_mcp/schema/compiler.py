from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from web_gui_mcp.schema.view_tree import ViewTree

StrategyText = Annotated[str, Field(max_length=240)]
StrategyItem = Annotated[str, Field(max_length=120)]


class CompilerBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, serialize_by_alias=True)


class CompilerStrategy(CompilerBaseModel):
    layout_intent: StrategyText | None = None
    primary_regions: list[StrategyItem] = Field(default_factory=list, max_length=12)
    omitted: list[StrategyItem] = Field(default_factory=list, max_length=12)
    notes: list[StrategyItem] = Field(default_factory=list, max_length=12)


class CompilerOutput(CompilerBaseModel):
    strategy: CompilerStrategy
    view_tree: ViewTree
