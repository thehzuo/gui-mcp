from __future__ import annotations

import json
import re
from typing import Any

from web_gui_mcp.render.bind import resolve_bind
from web_gui_mcp.render.css import render_css
from web_gui_mcp.render.runtime import render_runtime_tag
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import ResolvedDesignSystem
from web_gui_mcp.schema.tool_io import RenderedArtifact
from web_gui_mcp.schema.view_tree import ViewNode, ViewTree
from web_gui_mcp.store.ids import artifact_id_for_payload
from web_gui_mcp.util.escape import attr, h, safe_href, safe_json_script
from web_gui_mcp.util.size import byte_size

RENDERER_VERSION = "0.3.0"


def render_artifact_to_html(
    spec: ArtifactSpec,
    view_tree: ViewTree,
    resolved_design_system: ResolvedDesignSystem,
) -> RenderedArtifact:
    payload = {
        "spec": spec.model_dump(mode="json", by_alias=True),
        "view_tree": view_tree.model_dump(mode="json", by_alias=True),
        "design_system": resolved_design_system.selection.model_dump(mode="json", by_alias=True),
        "renderer_version": RENDERER_VERSION,
    }
    artifact_id = artifact_id_for_payload(payload)
    state_json = safe_json_script(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="{_csp()}">
  <title>{h(spec.title)}</title>
  <style>{render_css(resolved_design_system)}</style>
</head>
<body
  data-gui2-artifact="{attr(spec.artifact)}"
  data-gui2-id="{attr(artifact_id)}"
  data-gui2-version="{attr(spec.v)}"
  data-gui2-renderer="{attr(RENDERER_VERSION)}"
  data-gui2-design-system="{attr(resolved_design_system.pack_id)}"
>
  <script id="artifact-state" type="application/json">{state_json}</script>
  {_render_node(view_tree.root, spec)}
  {render_runtime_tag(True)}
</body>
</html>"""
    return RenderedArtifact(
        artifact_id=artifact_id,
        html=html,
        byte_size=byte_size(html),
        warnings=resolved_design_system.warnings,
    )


def _render_node(node: ViewNode, spec: ArtifactSpec) -> str:
    bound = resolve_bind(spec, node.bind) if node.bind else None
    children = "".join(_render_node(child, spec) for child in node.children)
    slots = {
        name: "".join(_render_node(child, spec) for child in slot_nodes)
        for name, slot_nodes in sorted(node.slots.items())
    }
    if node.type == "page":
        return f'<main class="gui2-shell" data-layout="{attr(node.props.get("layout", "doc_with_sticky_nav"))}">{children}</main>'
    if node.type == "hero":
        return _render_hero(spec.model_dump(mode="python"), node.props)
    if node.type == "section":
        title = _section_title(bound, node.props)
        heading = "" if _section_heading_is_suppressed(node, bound) else f"<h2>{h(title)}</h2>" if title else ""
        section_id = node.id or _section_dom_id(bound, node.bind)
        return f'<section class="gui2-section" id="{attr(section_id)}">{heading}{children}</section>'
    if node.type in {"grid", "stack", "split", "cluster"}:
        return f'<div class="gui2-{attr(node.type)}" data-variant="{attr(node.props.get("variant", ""))}">{children}</div>'
    if node.type in {"panel", "card", "evidence_card", "decision_card", "assumption_ledger"}:
        return _render_generic_card(node, bound, children)
    if node.type == "summary_strip":
        return _render_summary_strip(bound, node.props)
    if node.type == "metric_card":
        return _render_metric_card(node.props)
    if node.type == "callout":
        return _render_callout(bound, node.props)
    if node.type == "checklist":
        return _render_checklist(bound, node.props)
    if node.type in {"comparison_table", "tradeoff_grid", "risk_matrix", "trace_table"}:
        return _render_table_like(bound, node.props)
    if node.type == "timeline":
        return _render_timeline(bound)
    if node.type in {"flow_diagram", "dependency_graph"}:
        return _render_flow(bound)
    if node.type == "code_block":
        return _render_code(bound)
    if node.type == "diff_review":
        return _render_diff(bound)
    if node.type == "source_list":
        return _render_sources(bound)
    if node.type == "tabs":
        return _render_tabs(node, spec, slots)
    if node.type == "accordion":
        return f'<details class="gui2-panel"><summary>{h(node.props.get("label", "Details"))}</summary>{children}</details>'
    if node.type == "side_nav":
        return f'<nav class="gui2-panel gui2-side-nav" aria-label="Sections">{children or _render_side_nav(spec)}</nav>'
    if node.type == "section_nav_chips":
        return _render_section_nav_chips(bound, spec)
    if node.type == "sticky_panel":
        return f'<aside class="gui2-sticky-panel">{children}</aside>'
    if node.type == "inspector":
        return f'<aside class="gui2-panel"><div class="gui2-label">Inspector</div>{children}</aside>'
    if node.type == "action_bar":
        return f'<nav class="gui2-actions" aria-label="Artifact actions">{children}</nav>' if children else ""
    if node.type in {"copy_as_json", "copy_as_markdown", "copy_as_prompt", "export_json", "export_html", "emit_intent"}:
        return _render_action(node, bound)
    if node.type in {"file_tree", "schema_view", "api_contract", "log_excerpt"}:
        return _render_preformatted(bound, node.props)
    if node.type == "gallery_index":
        return _render_gallery_index(bound)
    raise TypeError(f"Unsupported ViewTree node type: {node.type}")


def _render_hero(data: dict[str, Any], props: dict[str, Any] | None = None) -> str:
    props = props or {}
    subtitle = f'<p>{h(data.get("subtitle"))}</p>' if data.get("subtitle") else ""
    figure = _render_hero_figure() if props.get("figure") == "md_html" or props.get("variant") == "editorial_index" else ""
    body = (
        '<div class="gui2-hero-copy">'
        '<div class="gui2-kicker">'
        f'<span class="gui2-badge">{h(str(data.get("artifact", "artifact")).replace("_", " "))}</span>'
        f'<span>{h(data.get("audience", ""))}</span>'
        f'<span>{h(data.get("density", ""))}</span>'
        "</div>"
        f"<h1>{h(data.get('title', 'Untitled'))}</h1>{subtitle}</div>"
    )
    if figure:
        return f'<header class="gui2-hero gui2-hero-editorial">{body}{figure}</header>'
    return (
        '<header class="gui2-hero">'
        f"{body}</header>"
    )


def _render_hero_figure() -> str:
    lines = "".join(
        f'<span class="gui2-fig-line gui2-fig-w{width}"></span>'
        for width in [90, 72, 82, 58, 88, 68, 78, 50, 70]
    )
    bars = "".join(f'<span class="gui2-fig-bar gui2-fig-bar-{index}"></span>' for index in range(1, 5))
    return (
        '<div class="gui2-hero-figure" aria-hidden="true">'
        '<div class="gui2-fig-pane gui2-fig-md"><span class="gui2-fig-tag">.md</span>'
        f"{lines}</div>"
        '<div class="gui2-fig-pane gui2-fig-html"><span class="gui2-fig-tag">.html</span>'
        '<span class="gui2-fig-line gui2-fig-w60"></span><span class="gui2-fig-block"></span>'
        f'<span class="gui2-fig-bars">{bars}</span>'
        '<span class="gui2-fig-line gui2-fig-w75"></span><span class="gui2-fig-line gui2-fig-w50"></span>'
        "</div></div>"
    )


def _render_section_nav_chips(bound: Any, spec: ArtifactSpec) -> str:
    if isinstance(bound, dict) and bound.get("kind") == "board":
        items = [
            (
                f"#gallery-{_slug(column.get('id') or column.get('title') or str(index + 1))}",
                str(column.get("title") or f"Group {index + 1}"),
                len(column.get("cards", [])),
            )
            for index, column in enumerate(bound.get("columns", []))
        ]
    else:
        items = [
            (
                f"#{_section_dom_id(section.model_dump(mode='python'), f'/sections/{index}')}",
                section.title or section.kind.replace("_", " ").title(),
                None,
            )
            for index, section in enumerate(spec.sections)
        ]
    links = "".join(
        f'<a href="{attr(href)}">{h(label)}{f"<span>{h(count)}</span>" if count is not None else ""}</a>'
        for href, label, count in items
    )
    return f'<nav class="gui2-nav-chips" aria-label="Artifact sections">{links}</nav>' if links else ""


def _render_gallery_index(bound: Any) -> str:
    if not isinstance(bound, dict) or bound.get("kind") != "board":
        return ""
    sections = []
    for index, column in enumerate(bound.get("columns", []), start=1):
        cards = column.get("cards", [])
        column_id = f"gallery-{_slug(column.get('id') or column.get('title') or str(index))}"
        intro = f'<p class="gui2-gallery-intro">{h(column.get("description"))}</p>' if column.get("description") else ""
        rendered_cards = "".join(_render_gallery_card(card, card_index) for card_index, card in enumerate(cards))
        sections.append(
            f'<section class="gui2-gallery-section" id="{attr(column_id)}">'
            '<div class="gui2-gallery-head">'
            f'<span class="gui2-gallery-index-num">{index:02d}</span>'
            f'<h2>{h(column.get("title") or f"Group {index}")}</h2>'
            f'<span class="gui2-gallery-count">{len(cards)} items</span>'
            f"</div>{intro}<div class=\"gui2-gallery-grid\">{rendered_cards}</div></section>"
        )
    return f'<div class="gui2-gallery-index">{"".join(sections)}</div>'


def _render_gallery_card(card: dict[str, Any], index: int) -> str:
    href = safe_href(card.get("href"))
    tag = "a" if href else "article"
    href_attr = f' href="{attr(href)}"' if href else ""
    meta = card.get("meta") or card.get("id") or ""
    body = card.get("body") or ""
    title = card.get("title") or "Untitled"
    return (
        f'<{tag} class="gui2-gallery-card gui2-gallery-tone-{attr(card.get("tone", "neutral"))}"{href_attr}>'
        f"{_render_gallery_thumb(index, card.get('tone', 'neutral'))}"
        '<div class="gui2-gallery-card-body">'
        f'<h3>{h(title)}</h3>{_paragraphs(body)}'
        f'<div class="gui2-gallery-file"><span>{h(meta)}</span><span aria-hidden="true">-&gt;</span></div>'
        f"</div></{tag}>"
    )


def _render_gallery_thumb(index: int, tone: str) -> str:
    mode = index % 4
    if mode == 0:
        shapes = '<i></i><i></i><i></i><b></b>'
    elif mode == 1:
        shapes = '<i></i><b></b><i></i><b></b>'
    elif mode == 2:
        shapes = '<em></em><i></i><i></i><b></b>'
    else:
        shapes = '<i></i><i></i><b></b><em></em>'
    return f'<div class="gui2-gallery-thumb" data-tone="{attr(tone)}" aria-hidden="true">{shapes}</div>'


def _slug(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-") or "item"


def _section_title(bound: Any, props: dict[str, Any]) -> str | None:
    if props.get("title"):
        return str(props["title"])
    if isinstance(bound, dict):
        return bound.get("title") or str(bound.get("kind", "")).replace("_", " ").title()
    return None


def _section_heading_is_suppressed(node: ViewNode, bound: Any) -> bool:
    if node.props.get("hide_heading") is True:
        return True
    if not isinstance(bound, dict) or bound.get("kind") != "board":
        return False
    child_types = {child.type for child in node.children}
    return bool(child_types) and child_types <= {"section_nav_chips", "gallery_index"}


def _section_dom_id(bound: Any, bind: str | None) -> str:
    index = ""
    if bind and bind.startswith("/sections/"):
        index = bind.rsplit("/", 1)[-1]
    label = "section"
    if isinstance(bound, dict):
        label = str(bound.get("title") or bound.get("kind") or "section")
    slug = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-") or "section"
    return f"section-{int(index) + 1}-{slug}" if index.isdigit() else slug


def _render_side_nav(spec: ArtifactSpec) -> str:
    links = []
    for index, section in enumerate(spec.sections):
        label = section.title or section.kind.replace("_", " ").title()
        section_id = _section_dom_id(section.model_dump(mode="python"), f"/sections/{index}")
        links.append(f'<a href="#{attr(section_id)}">{h(label)}</a>')
    return "".join(links)


def _render_generic_card(node: ViewNode, bound: Any, children: str) -> str:
    if children:
        return f'<article class="gui2-card">{children}</article>'
    if not isinstance(bound, dict):
        title = node.props.get("title")
        body = node.props.get("body")
        return f'<article class="gui2-card"><h3>{h(title)}</h3>{_paragraphs(body or "")}</article>'
    title = bound.get("title")
    body = bound.get("body") or bound.get("summary") or bound.get("description") or ""
    heading = f"<h3>{h(title)}</h3>" if title else ""
    return f'<article class="gui2-card">{heading}{_paragraphs(body)}</article>'


def _render_summary_strip(bound: Any, props: dict[str, Any]) -> str:
    items = bound.get("items", []) if isinstance(bound, dict) else props.get("items", [])
    cards = []
    for item in items:
        cards.append(
            f'<article class="gui2-card gui2-tone-{attr(item.get("tone", "neutral"))}">'
            f'<div class="gui2-label">{h(item.get("label"))}</div>'
            f'<div class="gui2-value">{h(item.get("value"))}</div></article>'
        )
    return f'<div class="gui2-summary-strip">{"".join(cards)}</div>'


def _render_metric_card(props: dict[str, Any]) -> str:
    return (
        f'<article class="gui2-card gui2-tone-{attr(props.get("tone", "neutral"))}">'
        f'<div class="gui2-label">{h(props.get("label"))}</div>'
        f'<div class="gui2-value">{h(props.get("value"))}</div></article>'
    )


def _render_callout(bound: Any, props: dict[str, Any]) -> str:
    data = bound if isinstance(bound, dict) else props
    title = f"<h3>{h(data.get('title'))}</h3>" if data.get("title") else ""
    return f'<aside class="gui2-callout gui2-tone-{attr(data.get("tone", "neutral"))}">{title}{_paragraphs(data.get("body", ""))}</aside>'


def _render_checklist(bound: Any, props: dict[str, Any]) -> str:
    items = bound.get("items", []) if isinstance(bound, dict) else props.get("items", [])
    rows = []
    for item in items:
        checked = " checked" if item.get("checked") else ""
        rows.append(
            f'<li><input type="checkbox" disabled{checked} aria-label="{attr(item.get("text", ""))}">'
            f'<span>{h(item.get("text"))}</span><span class="gui2-priority">{h(item.get("priority", ""))}</span></li>'
        )
    return f'<ul class="gui2-checklist">{"".join(rows)}</ul>'


def _render_table_like(bound: Any, props: dict[str, Any]) -> str:
    if isinstance(bound, dict) and bound.get("kind") == "comparison":
        columns = [{"key": "option", "label": "Option"}, {"key": "summary", "label": "Summary"}, {"key": "recommendation", "label": "Recommendation"}]
        rows = [
            {
                "option": option.get("label"),
                "summary": option.get("summary") or "; ".join(f"{key}: {value}" for key, value in option.get("attributes", {}).items()),
                "recommendation": option.get("recommendation") or "",
            }
            for option in bound.get("options", [])
        ]
    elif isinstance(bound, dict) and bound.get("kind") == "matrix":
        columns = [{"key": "x", "label": bound.get("x_axis", "X")}, {"key": "y", "label": bound.get("y_axis", "Y")}, {"key": "label", "label": "Finding"}]
        rows = bound.get("cells", [])
    else:
        columns = bound.get("columns", []) if isinstance(bound, dict) else props.get("columns", [])
        rows = bound.get("rows", []) if isinstance(bound, dict) else props.get("rows", [])
    header = "".join(f"<th>{h(column.get('label', column.get('key')))}</th>" for column in columns)
    body_rows = []
    for row in rows:
        body_rows.append("<tr>" + "".join(f"<td>{h(row.get(column.get('key'), ''))}</td>" for column in columns) + "</tr>")
    if not body_rows:
        body_rows.append(f'<tr><td colspan="{max(1, len(columns))}" class="gui2-muted">No rows</td></tr>')
    return f'<div class="gui2-table-wrap"><table><thead><tr>{header}</tr></thead><tbody>{"".join(body_rows)}</tbody></table></div>'


def _render_timeline(bound: Any) -> str:
    events = bound.get("events", []) if isinstance(bound, dict) else []
    rows = []
    for event in events:
        body = f'<p>{h(event.get("body"))}</p>' if event.get("body") else ""
        rows.append(f'<li><strong>{h(event.get("date") or event.get("status"))}</strong> {h(event.get("label"))}{body}</li>')
    return f'<ol class="gui2-timeline">{"".join(rows)}</ol>'


def _render_flow(bound: Any) -> str:
    if not isinstance(bound, dict):
        return ""
    nodes = "".join(
        f'<article class="gui2-card"><h3>{h(node.get("label"))}</h3>{_paragraphs(node.get("description") or "")}</article>'
        for node in bound.get("nodes", [])
    )
    labels = {node.get("id"): node.get("label") for node in bound.get("nodes", [])}
    edges = "".join(
        f'<li>{h(labels.get(edge.get("from"), edge.get("from")))} -> {h(labels.get(edge.get("to"), edge.get("to")))}'
        f'{": " + h(edge.get("label")) if edge.get("label") else ""}</li>'
        for edge in bound.get("edges", [])
    )
    return f'<div class="gui2-flow"><div class="gui2-flow-nodes">{nodes}</div><ul class="gui2-list">{edges}</ul></div>'


def _render_code(bound: Any) -> str:
    data = bound if isinstance(bound, dict) else {}
    lines = str(data.get("code", "")).splitlines() or [""]
    rendered = "".join(
        f'<span class="gui2-code-line" data-line="{line_no}">{h(line)}</span>'
        for line_no, line in enumerate(lines, start=1)
    )
    language = f'<span class="gui2-badge">{h(data.get("language"))}</span>' if data.get("language") else ""
    return f'{language}<pre class="gui2-code"><code>{rendered}</code></pre>{_annotations(data.get("annotations", []))}'


def _render_diff(bound: Any) -> str:
    if not isinstance(bound, dict):
        return ""
    files = []
    for file in bound.get("files", []):
        rows = []
        for hunk in file.get("hunks", []):
            if hunk.get("header"):
                rows.append(f'<tr><td colspan="3" class="gui2-muted">{h(hunk.get("header"))}</td></tr>')
            for line in hunk.get("lines", []):
                prefix = {"context": " ", "add": "+", "remove": "-"}.get(line.get("type"), " ")
                cls = "gui2-diff-add" if line.get("type") == "add" else "gui2-diff-remove" if line.get("type") == "remove" else ""
                line_no = line.get("new_line") if line.get("type") == "add" else line.get("old_line")
                rows.append(f'<tr class="{cls}"><td>{h(prefix)}</td><td>{h(line_no or "")}</td><td><code>{h(line.get("text"))}</code></td></tr>')
        files.append(
            f'<article class="gui2-panel"><h3>{h(file.get("path"))}</h3>'
            f'<div class="gui2-table-wrap"><table><tbody>{"".join(rows)}</tbody></table></div>'
            f'{_annotations(file.get("annotations", []))}</article>'
        )
    return f'<div class="gui2-stack">{"".join(files)}</div>'


def _render_sources(bound: Any) -> str:
    sources = bound if isinstance(bound, list) else bound.get("sources", []) if isinstance(bound, dict) else []
    items = []
    for source in sources:
        href = safe_href(source.get("url"))
        title = f'<a href="{attr(href)}" rel="noreferrer">{h(source.get("title"))}</a>' if href else h(source.get("title"))
        note = f'<div class="gui2-muted">{h(source.get("note"))}</div>' if source.get("note") else ""
        items.append(f"<li>{title}{note}</li>")
    return f'<ol class="gui2-list">{"".join(items)}</ol>'


def _render_tabs(node: ViewNode, spec: ArtifactSpec, slots: dict[str, str]) -> str:
    if slots:
        controls = []
        panels = []
        for index, (name, body) in enumerate(slots.items()):
            controls.append(f'<button class="gui2-tab" type="button" data-gui2-tab="{attr(name)}" aria-selected="{str(index == 0).lower()}">{h(name.replace("_", " ").title())}</button>')
            panels.append(f'<article class="gui2-tab-panel" data-gui2-panel="{attr(name)}"{" hidden" if index else ""}>{body}</article>')
        return f'<div class="gui2-tabs" data-gui2-tabs><div class="gui2-tablist">{"".join(controls)}</div><div class="gui2-tab-panels">{"".join(panels)}</div></div>'
    return "".join(_render_node(child, spec) for child in node.children)


def _render_action(node: ViewNode, bound: Any) -> str:
    data = bound if isinstance(bound, dict) else node.props
    label = data.get("label") or node.type.replace("_", " ").title()
    action = {
        "copy_as_json": "copy-json",
        "copy_as_markdown": "copy-payload",
        "copy_as_prompt": "copy-payload",
        "export_json": "export-json",
        "export_html": "copy-payload",
        "emit_intent": "copy-payload",
    }[node.type]
    payload = ""
    if node.type in {"copy_as_markdown", "copy_as_prompt", "emit_intent", "export_html"}:
        value = data.get("template") or data.get("payload") or data.get("intent") or ""
        payload = f' data-gui2-payload="{attr(json.dumps(str(value), ensure_ascii=False))}"'
    return f'<button class="gui2-button" type="button" data-gui2-action="{attr(action)}"{payload}>{h(label)}</button>'


def _render_preformatted(bound: Any, props: dict[str, Any]) -> str:
    value = bound if bound is not None else props.get("value", "")
    return f'<pre class="gui2-code"><code>{h(json.dumps(value, ensure_ascii=False, indent=2) if not isinstance(value, str) else value)}</code></pre>'


def _paragraphs(text: Any) -> str:
    if not text:
        return ""
    return "".join(
        f"<p>{'<br>'.join(h(line) for line in part.splitlines())}</p>"
        for part in str(text).split("\n\n")
    )


def _annotations(annotations: list[dict[str, Any]]) -> str:
    if not annotations:
        return ""
    return '<ul class="gui2-list">' + "".join(
        f'<li class="gui2-tone-{attr(note.get("severity", "info"))}">'
        f'{h("Line " + str(note["line"]) + ": " if note.get("line") else "")}{h(note.get("comment"))}</li>'
        for note in annotations
    ) + "</ul>"


def _csp() -> str:
    return (
        "default-src 'none'; "
        "img-src data: blob:; "
        "style-src 'unsafe-inline'; "
        "script-src 'unsafe-inline'; "
        "connect-src 'none'; "
        "frame-ancestors *; "
        "base-uri 'none'; "
        "form-action 'none'"
    )
