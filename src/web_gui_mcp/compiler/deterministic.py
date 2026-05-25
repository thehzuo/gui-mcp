from __future__ import annotations

from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemPack, DesignSystemSelection
from web_gui_mcp.schema.render_plan import RenderPlan
from web_gui_mcp.schema.view_tree import ViewNode, ViewTree

SECTION_NODE_MAP = {
    "summary": "summary_strip",
    "narrative": "panel",
    "callout": "callout",
    "checklist": "checklist",
    "table": "comparison_table",
    "comparison": "tradeoff_grid",
    "matrix": "risk_matrix",
    "timeline": "timeline",
    "flow": "flow_diagram",
    "code": "code_block",
    "diff_review": "diff_review",
    "board": "grid",
    "source_list": "source_list",
}


def deterministic_render_plan(
    spec: ArtifactSpec,
    pack: DesignSystemPack,
    selection: DesignSystemSelection,
) -> RenderPlan:
    if spec.render_plan is not None:
        return spec.render_plan
    recipe = _recipe_for(spec, pack, selection)
    if recipe is not None:
        return RenderPlan(
            composition=f"{recipe.id} recipe",
            layout=recipe.layout,
            first_screen=recipe.first_screen,
        )
    layout = {
        "code_review_explainer": "split_inspector",
        "design_variant_grid": "compare_and_decide",
        "research_report": "bento_brief",
        "custom_editor": "canvas_with_side_panel",
        "eval_run_report": "dashboard_grid",
        "agent_trace_explorer": "split_inspector",
        "launch_readiness_dashboard": "dashboard_grid",
    }.get(spec.artifact, "doc_with_sticky_nav")
    return RenderPlan(layout=layout)


def deterministic_view_tree(
    spec: ArtifactSpec,
    render_plan: RenderPlan,
    pack: DesignSystemPack,
    selection: DesignSystemSelection,
) -> ViewTree:
    section_nodes = [
        ViewNode(
            type="section",
            id=_section_id(section, index),
            bind=f"/sections/{index}",
            props={"layout": render_plan.layout},
            children=[ViewNode(type=_node_type_for(section.kind), bind=f"/sections/{index}")],
        )
        for index, section in enumerate(spec.sections)
    ]
    if spec.sources and not any(section.kind == "source_list" for section in spec.sections):
        section_nodes.append(
            ViewNode(
                type="section",
                id="sources",
                props={"title": "Sources"},
                children=[ViewNode(type="source_list", bind="/sources")],
            )
        )
    action_nodes = [
        ViewNode(type=action.kind, bind=f"/actions/{index}")
        for index, action in enumerate(spec.actions)
    ]
    if spec.artifact == "custom_editor" and not action_nodes:
        action_nodes.append(
            ViewNode(
                type="copy_as_json",
                id="copy_state",
                props={"label": "Copy artifact JSON", "data_path": "/"},
            )
        )
    body_type = "split" if render_plan.layout in {"split_inspector", "canvas_with_side_panel"} else "grid"
    root = ViewNode(
        type="page",
        props={"layout": render_plan.layout, "theme": selection.theme},
        children=[
            ViewNode(type="hero", bind="/"),
            ViewNode(
                type=body_type,
                id="artifact_body",
                props={"variant": render_plan.layout},
                children=section_nodes,
            ),
            ViewNode(type="action_bar", id="actions", children=action_nodes),
        ],
    )
    return ViewTree(root=root)


def _node_type_for(section_kind: str) -> str:
    return SECTION_NODE_MAP.get(section_kind, "panel")


def _section_id(section: object, index: int) -> str:
    section_id = getattr(section, "id", None)
    if section_id:
        return section_id
    kind = getattr(section, "kind", "section")
    return f"{kind}_{index + 1}"


def _recipe_for(
    spec: ArtifactSpec,
    pack: DesignSystemPack,
    selection: DesignSystemSelection,
):
    if selection.recipe:
        return pack.artifact_recipes.get(selection.recipe)
    for recipe in pack.artifact_recipes.values():
        if spec.artifact in recipe.applies_to:
            return recipe
    return None
