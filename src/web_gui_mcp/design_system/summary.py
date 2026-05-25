from __future__ import annotations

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
        token_aliases=sorted(pack.tokens)[:token_limit],
        recipes=sorted(pack.artifact_recipes),
    )
