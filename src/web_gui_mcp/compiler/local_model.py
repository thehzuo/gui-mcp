from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import get_args

from web_gui_mcp.compiler.model_providers import provider_from_config
from web_gui_mcp.design_system.summary import summarize_design_system
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.compiler import CompilerStrategy
from web_gui_mcp.schema.design_system import DesignSystemPack, DesignSystemSelection
from web_gui_mcp.schema.model import RendererModelConfig
from web_gui_mcp.schema.render_plan import LayoutKind, RenderPlan, RenderRegion
from web_gui_mcp.schema.tool_io import RenderQuality
from web_gui_mcp.schema.view_tree import ViewNode, ViewTree

_SECTION_BIND_RE = re.compile(r"^/sections/(\d+)(?:/.*)?$")
_VALID_LAYOUTS = set(get_args(LayoutKind))


@dataclass(frozen=True)
class CompileResult:
    render_plan: RenderPlan
    compiler_strategy: CompilerStrategy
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
    config = model_config or RendererModelConfig()
    provider = provider_from_config(config)
    compiler_output = provider.generate_compiler_output(
        artifact_spec=spec,
        design_system_summary=summarize_design_system(pack, max_tokens=config.max_tokens),
        quality=quality,
    )
    render_plan = derive_legacy_render_plan(
        spec=spec,
        view_tree=compiler_output.view_tree,
        strategy=compiler_output.strategy,
    )
    return CompileResult(
        render_plan=render_plan,
        compiler_strategy=compiler_output.strategy,
        view_tree=compiler_output.view_tree,
        warnings=[f"Compiled with {config.provider} studio model {config.model}."],
    )


def derive_legacy_render_plan(
    *,
    spec: ArtifactSpec,
    view_tree: ViewTree,
    strategy: CompilerStrategy | None = None,
) -> RenderPlan:
    root_layout = view_tree.root.props.get("layout") if isinstance(view_tree.root.props, dict) else None
    layout = root_layout if isinstance(root_layout, str) and root_layout in _VALID_LAYOUTS else _layout_from_tree(view_tree.root)
    return RenderPlan(
        composition=(strategy.layout_intent if strategy and strategy.layout_intent else "derived from compiler output"),
        layout=layout,  # type: ignore[arg-type]
        first_screen=_first_screen_section_kinds(spec, view_tree.root),
        detail_strategy=_detail_strategy(view_tree.root),
        navigation=_navigation_strategy(view_tree.root),
        regions=_derive_regions(spec, view_tree.root),
    )


def _layout_from_tree(root: ViewNode) -> str:
    if _has_node(root, "inspector"):
        return "split_inspector"
    if _has_node(root, "sticky_panel"):
        return "canvas_with_side_panel"
    if _has_node(root, "tabs"):
        return "compare_and_decide"
    if _has_node(root, "risk_matrix") or _has_node(root, "metric_card"):
        return "dashboard_grid"
    if _has_node(root, "gallery_index"):
        return "bento_brief"
    if _has_node(root, "grid"):
        return "bento_brief"
    return "doc_with_sticky_nav"


def _navigation_strategy(root: ViewNode) -> str:
    if _has_node(root, "tabs"):
        return "tabs"
    if _has_node(root, "side_nav"):
        return "sticky_section_index"
    return "none"


def _detail_strategy(root: ViewNode) -> str:
    if _has_node(root, "tabs"):
        return "tabs"
    if _has_node(root, "accordion"):
        return "collapsible"
    if _has_node(root, "inspector") or _has_node(root, "sticky_panel"):
        return "side_panel"
    return "inline"


def _first_screen_section_kinds(spec: ArtifactSpec, root: ViewNode) -> list[str]:
    kinds: list[str] = []
    for node in _walk_nodes(root):
        index = _bound_section_index(node.bind)
        if index is None or index >= len(spec.sections):
            continue
        kind = spec.sections[index].kind
        if kind not in kinds:
            kinds.append(kind)
        if len(kinds) >= 12:
            break
    return kinds


def _derive_regions(spec: ArtifactSpec, root: ViewNode) -> list[RenderRegion]:
    regions: list[RenderRegion] = []
    for index, child in enumerate(root.children[:16]):
        regions.append(
            RenderRegion(
                id=child.id or f"{child.type}_{index + 1}",
                title=child.props.get("title") if isinstance(child.props.get("title"), str) else None,
                section_ids=_section_ids_for_subtree(spec, child),
                role=_region_role(child),
            )
        )
    return regions


def _region_role(node: ViewNode) -> str:
    if node.type == "side_nav" or _has_node(node, "side_nav"):
        return "navigation"
    if node.type == "action_bar" or _has_node(node, "action_bar"):
        return "actions"
    if node.type in {"inspector", "sticky_panel"} or _has_node(node, "inspector") or _has_node(node, "sticky_panel"):
        return "details"
    return "primary"


def _section_ids_for_subtree(spec: ArtifactSpec, node: ViewNode) -> list[str]:
    section_ids: list[str] = []
    for child in _walk_nodes(node):
        index = _bound_section_index(child.bind)
        if index is None or index >= len(spec.sections):
            continue
        section = spec.sections[index]
        section_id = section.id or f"{section.kind}_{index + 1}"
        if section_id not in section_ids:
            section_ids.append(section_id)
    return section_ids


def _bound_section_index(bind: str | None) -> int | None:
    if bind is None:
        return None
    match = _SECTION_BIND_RE.fullmatch(bind)
    if not match:
        return None
    return int(match.group(1))


def _has_node(node: ViewNode, node_type: str) -> bool:
    return any(child.type == node_type for child in _walk_nodes(node))


def _walk_nodes(node: ViewNode):
    yield node
    for child in node.children:
        yield from _walk_nodes(child)
    for slot_nodes in node.slots.values():
        for child in slot_nodes:
            yield from _walk_nodes(child)
