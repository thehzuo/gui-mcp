from __future__ import annotations

from web_gui_mcp.design_system.resolver import render_css_variables
from web_gui_mcp.schema.design_system import ResolvedDesignSystem


def render_css(resolved: ResolvedDesignSystem) -> str:
    return (
        render_css_variables(resolved)
        + "\n"
        + """
* { box-sizing: border-box; }
[hidden] { display: none !important; }
html { background: var(--gui2-color-surface-canvas); color: var(--gui2-color-text-primary); }
body {
  margin: 0;
  background: var(--gui2-color-surface-canvas);
  color: var(--gui2-color-text-primary);
  font: 400 var(--gui2-font-size-body)/var(--gui2-line-height-body) var(--gui2-font-family-sans);
  letter-spacing: 0;
}
a { color: var(--gui2-color-accent-primary); text-decoration: none; }
a:hover { text-decoration: underline; }
p { margin: 0; max-width: 74ch; color: var(--gui2-color-text-secondary); }
p + p { margin-top: .8em; }
h1, h2, h3 { margin: 0; line-height: 1.14; letter-spacing: 0; }
button, input, textarea, select { font: inherit; }
.gui2-shell {
  max-width: 1280px;
  margin: 0 auto;
  padding: clamp(16px, 3vw, 36px);
}
.gui2-hero {
  display: grid;
  gap: var(--gui2-space-sm);
  padding: 0 0 var(--gui2-space-lg);
  border-bottom: 1px solid var(--gui2-color-border-subtle);
  margin-bottom: var(--gui2-space-lg);
}
.gui2-hero h1 {
  max-width: 24ch;
  font: 750 var(--gui2-font-size-h1)/1.04 var(--gui2-font-family-sans);
}
.gui2-kicker, .gui2-label, .gui2-muted {
  color: var(--gui2-color-text-secondary);
  font-size: var(--gui2-font-size-small);
}
.gui2-kicker { display: flex; flex-wrap: wrap; gap: var(--gui2-space-xs); align-items: center; }
.gui2-badge {
  display: inline-flex;
  align-items: center;
  min-height: 24px;
  padding: 3px 9px;
  border: 1px solid var(--gui2-color-border-subtle);
  border-radius: 999px;
  background: var(--gui2-color-surface-raised);
  color: var(--gui2-color-text-secondary);
  font-size: var(--gui2-font-size-small);
}
.gui2-grid, .gui2-stack, .gui2-split, .gui2-cluster {
  display: grid;
  gap: var(--gui2-space-md);
}
.gui2-grid { grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
.gui2-stack { grid-template-columns: 1fr; }
.gui2-split { grid-template-columns: minmax(0, 1.35fr) minmax(280px, .65fr); align-items: start; }
.gui2-cluster { display: flex; flex-wrap: wrap; align-items: center; }
.gui2-section {
  display: grid;
  gap: var(--gui2-space-sm);
  min-width: 0;
}
.gui2-section > h2 {
  font-size: var(--gui2-font-size-h2);
}
.gui2-panel, .gui2-card, .gui2-callout {
  display: grid;
  align-content: start;
  gap: var(--gui2-space-sm);
  min-width: 0;
  padding: var(--gui2-space-md);
  border: 1px solid var(--gui2-color-border-subtle);
  border-radius: var(--gui2-radius-md);
  background: var(--gui2-color-surface-panel);
  box-shadow: var(--gui2-shadow-panel);
}
.gui2-card { border-left: 4px solid var(--gui2-color-border-subtle); }
.gui2-sticky-panel {
  position: sticky;
  top: var(--gui2-space-md);
  align-self: start;
  min-width: 0;
}
.gui2-side-nav { gap: 0; padding: var(--gui2-space-sm); }
.gui2-side-nav a {
  display: block;
  padding: 8px 10px;
  border-radius: var(--gui2-radius-sm);
  color: var(--gui2-color-text-secondary);
}
.gui2-side-nav a:hover {
  background: var(--gui2-color-surface-raised);
  color: var(--gui2-color-text-primary);
  text-decoration: none;
}
.gui2-tone-good { border-left-color: var(--gui2-color-accent-good); }
.gui2-tone-warning { border-left-color: var(--gui2-color-accent-warning); }
.gui2-tone-danger { border-left-color: var(--gui2-color-accent-danger); }
.gui2-tone-info { border-left-color: var(--gui2-color-accent-primary); }
.gui2-summary-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: var(--gui2-space-sm);
}
.gui2-value { font-weight: 700; }
.gui2-list, .gui2-checklist, .gui2-timeline { margin: 0; padding-left: 1.2rem; }
.gui2-checklist { list-style: none; padding-left: 0; }
.gui2-checklist li { display: flex; gap: var(--gui2-space-sm); padding: 6px 0; }
.gui2-priority { margin-left: auto; color: var(--gui2-color-text-secondary); font-size: var(--gui2-font-size-small); }
.gui2-table-wrap {
  overflow-x: auto;
  border: 1px solid var(--gui2-color-border-subtle);
  border-radius: var(--gui2-radius-md);
  background: var(--gui2-color-surface-panel);
}
table { width: 100%; min-width: 520px; border-collapse: collapse; }
th, td { padding: 10px 12px; border-bottom: 1px solid var(--gui2-color-border-subtle); text-align: left; vertical-align: top; }
th { color: var(--gui2-color-text-secondary); background: var(--gui2-color-surface-raised); font-size: var(--gui2-font-size-small); }
tr:last-child td { border-bottom: 0; }
.gui2-code {
  overflow: auto;
  margin: 0;
  padding: var(--gui2-space-md);
  border-radius: var(--gui2-radius-md);
  background: #111827;
  color: #f9fafb;
  font-family: var(--gui2-font-family-mono);
  font-size: 13px;
}
.gui2-code-line { display: block; min-height: 1.45em; white-space: pre; }
.gui2-code-line::before {
  content: attr(data-line);
  display: inline-block;
  width: 4ch;
  margin-right: 12px;
  color: #9ca3af;
  text-align: right;
}
.gui2-diff-add { background: rgba(31, 143, 77, .12); }
.gui2-diff-remove { background: rgba(201, 31, 44, .12); }
.gui2-actions { display: flex; flex-wrap: wrap; gap: var(--gui2-space-sm); margin-top: var(--gui2-space-lg); }
.gui2-button {
  border: 1px solid var(--gui2-color-accent-primary);
  border-radius: var(--gui2-radius-sm);
  background: var(--gui2-color-accent-primary);
  color: #fff;
  padding: 8px 12px;
  cursor: pointer;
}
.gui2-button.secondary { background: transparent; color: var(--gui2-color-accent-primary); }
.gui2-button[data-copied="true"]::after { content: " copied"; }
.gui2-tabs { border: 1px solid var(--gui2-color-border-subtle); border-radius: var(--gui2-radius-md); overflow: clip; }
.gui2-tablist { display: flex; flex-wrap: wrap; gap: var(--gui2-space-xs); padding: var(--gui2-space-sm); background: var(--gui2-color-surface-raised); }
.gui2-tab { border: 1px solid transparent; border-radius: var(--gui2-radius-sm); background: transparent; padding: 7px 10px; cursor: pointer; }
.gui2-tab[aria-selected="true"] { background: var(--gui2-color-text-primary); color: var(--gui2-color-surface-panel); }
.gui2-tab-panels { padding: var(--gui2-space-md); }
.gui2-flow { display: grid; gap: var(--gui2-space-sm); }
.gui2-flow-nodes { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: var(--gui2-space-sm); }
.gui2-board { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: var(--gui2-space-md); }
.gui2-board-column { display: grid; gap: var(--gui2-space-sm); align-content: start; padding: var(--gui2-space-md); border: 1px solid var(--gui2-color-border-subtle); border-radius: var(--gui2-radius-md); background: var(--gui2-color-surface-raised); }
@media (max-width: 760px) {
  .gui2-split { grid-template-columns: 1fr; }
  .gui2-shell { padding: 14px; }
}
""".strip()
    )
