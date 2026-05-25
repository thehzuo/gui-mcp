from __future__ import annotations

from web_gui_mcp.schema.design_system import DesignSystemPack
from web_gui_mcp.schema.lint import LintIssue, LintResult


def lint_design_system_pack(pack: DesignSystemPack) -> LintResult:
    issues: list[LintIssue] = []
    for component_id, component in pack.components.items():
        if component.view_node_type not in pack.constraints.allowed_nodes:
            issues.append(
                LintIssue(
                    check="design_system",
                    severity="error",
                    message=f"Component {component_id} references unsupported node type.",
                    path=f"/components/{component_id}/view_node_type",
                )
            )
    for recipe_id, recipe in pack.artifact_recipes.items():
        if recipe.layout not in pack.layouts:
            issues.append(
                LintIssue(
                    check="design_system",
                    severity="error",
                    message=f"Recipe {recipe_id} references unknown layout.",
                    path=f"/artifact_recipes/{recipe_id}/layout",
                )
            )
    return LintResult(ok=not any(issue.severity == "error" for issue in issues), issues=issues)
