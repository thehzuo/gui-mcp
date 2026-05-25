from __future__ import annotations

from web_gui_mcp.render.bind import BindError, resolve_bind
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemPack, DesignSystemSelection
from web_gui_mcp.schema.lint import LintIssue, LintResult
from web_gui_mcp.schema.view_tree import ViewNode, ViewTree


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
    if spec is not None and node.bind:
        try:
            resolve_bind(spec, node.bind)
        except BindError:
            issues.append(
                LintIssue(
                    check="bind",
                    severity="error",
                    message=f"Unresolved bind path: {node.bind}",
                    path=f"{path}/bind",
                )
            )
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
