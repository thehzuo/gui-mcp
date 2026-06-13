from __future__ import annotations

from web_gui_mcp.render.bind import BindError, resolve_bind
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemPack, DesignSystemSelection
from web_gui_mcp.schema.lint import LintIssue, LintResult
from web_gui_mcp.schema.view_tree import ViewNode, ViewTree

_SEMANTIC_NODE_KINDS = {
    "summary_strip": {"summary"},
    "callout": {"callout"},
    "checklist": {"checklist"},
    "comparison_table": {"table", "comparison"},
    "tradeoff_grid": {"comparison"},
    "risk_matrix": {"matrix"},
    "timeline": {"timeline"},
    "flow_diagram": {"flow"},
    "dependency_graph": {"flow"},
    "source_list": {"source_list"},
    "code_block": {"code"},
    "diff_review": {"diff_review"},
    "gallery_index": {"board"},
    "file_tree": {"diff_review", "code"},
    "schema_view": {"code", "table"},
    "api_contract": {"code", "table"},
    "log_excerpt": {"code"},
    "trace_table": {"table"},
}

_DATA_FIELDS_BY_KIND = {
    "summary": ("items",),
    "checklist": ("items",),
    "table": ("rows",),
    "comparison": ("options",),
    "matrix": ("cells",),
    "timeline": ("events",),
    "flow": ("nodes",),
    "code": ("code",),
    "diff_review": ("files",),
    "source_list": ("sources",),
    "callout": ("body",),
    "narrative": ("body",),
    "board": ("columns",),
}


def lint_view_tree(
    view_tree: ViewTree,
    spec: ArtifactSpec | None = None,
    pack: DesignSystemPack | None = None,
    selection: DesignSystemSelection | None = None,
) -> LintResult:
    issues: list[LintIssue] = []
    _lint_node(view_tree.root, spec, pack, issues, path="/root")
    if spec is not None and not _has_node(view_tree.root, "hero"):
        issues.append(
            LintIssue(check="information_hierarchy", severity="warning", message="ViewTree has no hero node.")
        )
    return LintResult(ok=not any(issue.severity == "error" for issue in issues), issues=issues)


def _lint_node(
    node: ViewNode,
    spec: ArtifactSpec | None,
    pack: DesignSystemPack | None,
    issues: list[LintIssue],
    path: str,
) -> None:
    if pack is not None and node.type not in pack.constraints.allowed_nodes:
        issues.append(
            LintIssue(
                check="view_tree",
                severity="error",
                message=f"Node type {node.type} is not allowed by the design system.",
                path=f"{path}/type",
            )
        )
    bound_data = None
    bind_ok = True
    if spec is not None and node.bind:
        try:
            bound_data = resolve_bind(spec, node.bind)
        except BindError:
            bind_ok = False
            issues.append(
                LintIssue(
                    check="bind",
                    severity="error",
                    message=f"Unresolved bind path: {node.bind}",
                    path=f"{path}/bind",
                )
            )
    if spec is not None and bind_ok:
        _lint_semantic_bind(node, spec, bound_data, issues, path)
    for index, child in enumerate(node.children):
        _lint_node(child, spec, pack, issues, f"{path}/children/{index}")
    for slot_name, slot_nodes in node.slots.items():
        for index, child in enumerate(slot_nodes):
            _lint_node(child, spec, pack, issues, f"{path}/slots/{slot_name}/{index}")


def _has_node(node: ViewNode, node_type: str) -> bool:
    return (
        node.type == node_type
        or any(_has_node(child, node_type) for child in node.children)
        or any(_has_node(child, node_type) for nodes in node.slots.values() for child in nodes)
    )


def _lint_semantic_bind(
    node: ViewNode,
    spec: ArtifactSpec,
    bound_data: object,
    issues: list[LintIssue],
    path: str,
) -> None:
    compatible_kinds = _SEMANTIC_NODE_KINDS.get(node.type)
    if compatible_kinds is None:
        return
    if node.bind is None:
        issues.append(
            LintIssue(
                check="semantic_bind",
                severity="error",
                message=f"{node.type} must bind to compatible artifact data.",
                path=f"{path}/bind",
            )
        )
        return
    if node.type == "source_list" and node.bind == "/sources":
        if not spec.sources:
            _empty_data_issue(node, issues, path, node.bind)
        return
    if not isinstance(bound_data, dict):
        issues.append(
            LintIssue(
                check="semantic_bind",
                severity="error",
                message=f"{node.type} must bind to a compatible section, not {node.bind}.",
                path=f"{path}/bind",
            )
        )
        return
    section_kind = bound_data.get("kind")
    if not isinstance(section_kind, str) or section_kind not in compatible_kinds:
        expected = ", ".join(sorted(compatible_kinds))
        issues.append(
            LintIssue(
                check="semantic_bind",
                severity="error",
                message=f"{node.type} requires {expected} data, got {section_kind or node.bind}.",
                path=f"{path}/bind",
            )
        )
        return
    if not _has_renderable_data(section_kind, bound_data):
        _empty_data_issue(node, issues, path, node.bind)


def _has_renderable_data(section_kind: str, data: dict[str, object]) -> bool:
    for field_name in _DATA_FIELDS_BY_KIND.get(section_kind, ()):
        value = data.get(field_name)
        if isinstance(value, list) and value:
            return True
        if isinstance(value, str) and value.strip():
            return True
    return False


def _empty_data_issue(
    node: ViewNode,
    issues: list[LintIssue],
    path: str,
    bind: str,
) -> None:
    issues.append(
        LintIssue(
            check="semantic_bind",
            severity="error",
            message=f"{node.type} has no renderable data at {bind}.",
            path=f"{path}/bind",
        )
    )
