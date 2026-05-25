from __future__ import annotations

from web_gui_mcp.schema.design_system import (
    DesignSystemPack,
    DesignSystemSelection,
    DesignToken,
    ResolvedDesignSystem,
)


def resolve_design_system(
    pack: DesignSystemPack,
    selection: DesignSystemSelection | None = None,
) -> ResolvedDesignSystem:
    selection = selection or DesignSystemSelection(pack_id=pack.id)
    tokens: dict[str, DesignToken] = dict(pack.tokens)
    warnings: list[str] = []
    for theme_id in [selection.mode, selection.density, selection.theme]:
        theme = pack.themes.get(theme_id)
        if theme is None:
            warnings.append(f"Unknown theme layer: {theme_id}")
            continue
        tokens.update(theme.tokens)
    resolved: dict[str, DesignToken] = {}
    for name in tokens:
        resolved[name] = _resolve_token(name, tokens, [], warnings)
    css_variables = {css_var_name(name): _token_to_css(token.value) for name, token in resolved.items()}
    return ResolvedDesignSystem(
        selection=selection,
        pack_id=pack.id,
        pack_version=pack.version,
        tokens=resolved,
        css_variables=css_variables,
        warnings=warnings,
    )


def css_var_name(token_name: str) -> str:
    return "--gui2-" + token_name.replace(".", "-").replace("_", "-")


def render_css_variables(resolved: ResolvedDesignSystem) -> str:
    lines = [":root {"]
    for name in sorted(resolved.css_variables):
        lines.append(f"  {name}: {resolved.css_variables[name]};")
    lines.append("}")
    return "\n".join(lines)


def _resolve_token(
    name: str,
    tokens: dict[str, DesignToken],
    stack: list[str],
    warnings: list[str],
) -> DesignToken:
    token = tokens[name]
    if isinstance(token.value, str) and token.value.startswith("{") and token.value.endswith("}"):
        target = token.value[1:-1]
        if target in stack:
            warnings.append(f"Token alias cycle: {' -> '.join([*stack, target])}")
            return token
        if target not in tokens:
            warnings.append(f"Unresolved token alias: {name} -> {target}")
            return token
        target_token = _resolve_token(target, tokens, [*stack, name], warnings)
        return DesignToken.model_validate(
            {
                "$value": target_token.value,
                "$type": token.type,
                "$description": token.description,
                "$extensions": token.extensions,
            }
        )
    return token


def _token_to_css(value: object) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    return str(value)
