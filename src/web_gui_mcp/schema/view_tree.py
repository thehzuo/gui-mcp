from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ALLOWED_NODE_TYPES = frozenset(
    {
        "page",
        "hero",
        "section",
        "grid",
        "split",
        "stack",
        "cluster",
        "panel",
        "card",
        "tabs",
        "accordion",
        "sticky_panel",
        "side_nav",
        "section_nav_chips",
        "action_bar",
        "inspector",
        "summary_strip",
        "metric_card",
        "callout",
        "checklist",
        "comparison_table",
        "tradeoff_grid",
        "risk_matrix",
        "timeline",
        "flow_diagram",
        "dependency_graph",
        "evidence_card",
        "source_list",
        "decision_card",
        "assumption_ledger",
        "code_block",
        "diff_review",
        "file_tree",
        "schema_view",
        "api_contract",
        "log_excerpt",
        "trace_table",
        "gallery_index",
        "copy_as_prompt",
        "copy_as_markdown",
        "copy_as_json",
        "export_json",
        "export_html",
        "emit_intent",
    }
)

_ID_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_\-:.]*$")
_BIND_RE = re.compile(r"^(/([A-Za-z0-9_\-]+|\d+))*$|^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z0-9_\-]+|\.\d+)*$")
_UNSAFE_PROP_NAMES = {"html", "inner_html", "outer_html", "srcdoc", "style", "css", "script", "javascript"}


class ViewTreeBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ViewNode(ViewTreeBaseModel):
    type: str
    id: str | None = Field(default=None, max_length=96)
    props: dict[str, Any] = Field(default_factory=dict)
    bind: str | None = Field(default=None, max_length=240)
    children: list[ViewNode] = Field(default_factory=list, max_length=120)
    slots: dict[str, list[ViewNode]] = Field(default_factory=dict)

    @field_validator("type")
    @classmethod
    def validate_type(cls, value: str) -> str:
        if value not in ALLOWED_NODE_TYPES:
            raise ValueError(f"Unsupported ViewTree node type: {value}")
        return value

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str | None) -> str | None:
        if value is not None and not _ID_RE.fullmatch(value):
            raise ValueError("ViewNode id must be a stable identifier.")
        return value

    @field_validator("bind")
    @classmethod
    def validate_bind(cls, value: str | None) -> str | None:
        if value is not None and value != "/" and (not _BIND_RE.fullmatch(value) or ".." in value):
            raise ValueError("ViewNode bind must be a safe JSON pointer or dotted path.")
        return value

    @field_validator("props")
    @classmethod
    def validate_props(cls, props: dict[str, Any]) -> dict[str, Any]:
        for key, value in props.items():
            normalized = key.lower().replace("-", "_")
            if normalized.startswith("on") or normalized in _UNSAFE_PROP_NAMES:
                raise ValueError(f"Unsafe ViewNode prop: {key}")
            _validate_safe_prop_value(value, key)
        return props

    @field_validator("slots")
    @classmethod
    def validate_slots(cls, slots: dict[str, list[ViewNode]]) -> dict[str, list[ViewNode]]:
        for key in slots:
            if not _ID_RE.fullmatch(key):
                raise ValueError("Slot names must be stable identifiers.")
        return slots


class ViewTree(ViewTreeBaseModel):
    root: ViewNode

    @model_validator(mode="after")
    def validate_root(self) -> ViewTree:
        if self.root.type != "page":
            raise ValueError("ViewTree root must be a page node.")
        return self


def _validate_safe_prop_value(value: Any, key: str) -> None:
    if isinstance(value, str):
        lower = value.casefold()
        if "</script" in lower or "javascript:" in lower:
            raise ValueError(f"Unsafe ViewNode prop value for {key}")
    elif isinstance(value, list):
        for item in value:
            _validate_safe_prop_value(item, key)
    elif isinstance(value, dict):
        for child_key, child_value in value.items():
            if str(child_key).lower().startswith("on"):
                raise ValueError(f"Unsafe nested ViewNode prop: {child_key}")
            _validate_safe_prop_value(child_value, str(child_key))
