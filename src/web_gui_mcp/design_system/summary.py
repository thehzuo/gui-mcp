from __future__ import annotations

from typing import Any

from web_gui_mcp.schema.design_system import DesignSystemPack, DesignSystemSummary


def summarize_design_system(pack: DesignSystemPack, max_tokens: int = 1200) -> DesignSystemSummary:
    token_limit = max(20, min(80, max_tokens // 20))
    themes = sorted(
        theme_id
        for theme_id in pack.themes
        if theme_id not in {"light", "dark", "compact", "normal", "comfortable", "presentation"}
    )
    return DesignSystemSummary(
        pack_id=pack.id,
        version=pack.version,
        themes=themes,
        modes=[mode for mode in ["light", "dark"] if mode in pack.themes],
        densities=[
            density
            for density in ["compact", "normal", "comfortable", "presentation"]
            if density in pack.themes
        ],
        allowed_nodes=pack.constraints.allowed_nodes,
        components=sorted(pack.components)[:60],
        component_contracts=_component_contracts(pack, max_tokens=max_tokens),
        token_aliases=sorted(pack.tokens)[:token_limit],
        recipes=sorted(pack.artifact_recipes),
    )


def _component_contracts(pack: DesignSystemPack, max_tokens: int) -> dict[str, dict[str, Any]]:
    max_contracts = max(8, min(28, max_tokens // 160))
    contracts: dict[str, dict[str, Any]] = {}
    priority = [
        "page",
        "hero",
        "section",
        "section_nav_chips",
        "gallery_index",
        "tradeoff_grid",
        "decision_card",
        "evidence_card",
        "assumption_ledger",
        "inspector",
        "sticky_panel",
        "action_bar",
    ]
    component_ids = [node_type for node_type in priority if node_type in pack.components]
    component_ids.extend(component_id for component_id in sorted(pack.components) if component_id not in component_ids)
    for component_id in component_ids:
        component = pack.components[component_id]
        contract: dict[str, Any] = {}
        if component.description:
            contract["description"] = component.description
        if component.props_schema:
            contract["props_schema"] = component.props_schema
        if component.variants:
            contract["variants"] = sorted(component.variants)
        if contract:
            contracts[component.view_node_type] = contract
        if len(contracts) >= max_contracts:
            break
    return contracts
