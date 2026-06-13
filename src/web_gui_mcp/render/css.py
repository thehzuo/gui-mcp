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
html {
  scroll-behavior: smooth;
  background: var(--gui2-color-surface-canvas);
  color: var(--gui2-color-text-primary);
}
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
code { font-family: var(--gui2-font-family-mono); }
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
.gui2-hero-copy {
  display: grid;
  gap: var(--gui2-space-sm);
  min-width: 0;
}
.gui2-hero-editorial {
  grid-template-columns: minmax(0, 1fr) minmax(260px, 360px);
  align-items: end;
  gap: clamp(28px, 5vw, 64px);
  padding-top: clamp(28px, 6vw, 72px);
}
.gui2-hero-editorial h1 {
  font-family: var(--gui2-font-family-serif, ui-serif, Georgia, "Times New Roman", Times, serif);
  font-weight: 520;
  max-width: 16ch;
}
.gui2-hero-editorial .gui2-kicker {
  text-transform: uppercase;
  font-family: var(--gui2-font-family-mono);
}
.gui2-hero-editorial .gui2-kicker::before {
  content: "";
  display: inline-block;
  width: 26px;
  height: 1px;
  background: var(--gui2-color-accent-primary);
}
.gui2-hero-figure {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  align-items: end;
}
.gui2-fig-pane {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 7px;
  aspect-ratio: 4 / 5;
  padding: 14px;
  border: 1px solid var(--gui2-color-border-subtle);
  border-radius: var(--gui2-radius-lg);
  background: var(--gui2-color-surface-panel);
}
.gui2-fig-md {
  background: var(--gui2-color-surface-raised);
  transform: rotate(-2deg) translateY(6px);
  opacity: .76;
}
.gui2-fig-html {
  border-color: var(--gui2-color-text-primary);
  transform: rotate(1.5deg);
  box-shadow: var(--gui2-shadow-panel);
}
.gui2-fig-tag {
  position: absolute;
  top: -10px;
  left: 12px;
  padding: 2px 7px;
  border: 1px solid var(--gui2-color-border-subtle);
  border-radius: var(--gui2-radius-sm);
  background: var(--gui2-color-surface-canvas);
  color: var(--gui2-color-text-secondary);
  font: 600 10px/1.2 var(--gui2-font-family-mono);
}
.gui2-fig-html .gui2-fig-tag {
  border-color: var(--gui2-color-text-primary);
  color: var(--gui2-color-text-primary);
}
.gui2-fig-line {
  display: block;
  height: 6px;
  border-radius: 999px;
  background: var(--gui2-color-border-subtle);
}
.gui2-fig-w90 { width: 90%; }
.gui2-fig-w88 { width: 88%; }
.gui2-fig-w82 { width: 82%; }
.gui2-fig-w78 { width: 78%; }
.gui2-fig-w75 { width: 75%; }
.gui2-fig-w72 { width: 72%; }
.gui2-fig-w70 { width: 70%; }
.gui2-fig-w68 { width: 68%; }
.gui2-fig-w60 { width: 60%; }
.gui2-fig-w58 { width: 58%; }
.gui2-fig-w50 { width: 50%; }
.gui2-fig-block {
  position: relative;
  flex: 1;
  border-radius: var(--gui2-radius-sm);
  background: color-mix(in srgb, var(--gui2-color-accent-warning) 20%, var(--gui2-color-surface-raised));
  overflow: hidden;
}
.gui2-fig-block::after {
  content: "";
  position: absolute;
  inset: 28% 18%;
  border: 2px solid var(--gui2-color-accent-primary);
  border-radius: 50%;
  opacity: .72;
}
.gui2-fig-bars {
  display: flex;
  align-items: end;
  gap: 6px;
}
.gui2-fig-bar {
  flex: 1;
  border-radius: 3px 3px 0 0;
}
.gui2-fig-bar-1 { height: 14px; background: var(--gui2-color-accent-good); }
.gui2-fig-bar-2 { height: 26px; background: var(--gui2-color-accent-primary); }
.gui2-fig-bar-3 { height: 18px; background: var(--gui2-color-border-subtle); }
.gui2-fig-bar-4 { height: 30px; background: var(--gui2-color-text-primary); }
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
.gui2-nav-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.gui2-nav-chips a {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 7px 13px;
  border: 1px solid var(--gui2-color-border-subtle);
  border-radius: 999px;
  background: var(--gui2-color-surface-panel);
  color: var(--gui2-color-text-secondary);
  font-size: var(--gui2-font-size-small);
}
.gui2-nav-chips a:hover {
  border-color: var(--gui2-color-text-primary);
  color: var(--gui2-color-text-primary);
  text-decoration: none;
}
.gui2-nav-chips span {
  font: 600 10px/1 var(--gui2-font-family-mono);
  color: var(--gui2-color-accent-primary);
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
.gui2-gallery-index {
  display: grid;
  gap: clamp(44px, 7vw, 80px);
}
.gui2-gallery-section {
  display: grid;
  gap: var(--gui2-space-md);
  scroll-margin-top: var(--gui2-space-lg);
}
.gui2-gallery-section:target {
  outline: 2px solid color-mix(in srgb, var(--gui2-color-accent-primary) 42%, transparent);
  outline-offset: 12px;
}
.gui2-gallery-head {
  display: flex;
  align-items: baseline;
  gap: 16px;
}
.gui2-gallery-index-num {
  width: 36px;
  color: var(--gui2-color-accent-primary);
  font: 700 13px/1 var(--gui2-font-family-mono);
}
.gui2-gallery-head h2 {
  font-family: var(--gui2-font-family-serif, ui-serif, Georgia, "Times New Roman", Times, serif);
  font-weight: 520;
  font-size: var(--gui2-font-size-h2);
}
.gui2-gallery-count {
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--gui2-color-surface-raised);
  color: var(--gui2-color-text-secondary);
  font: 600 11px/1.2 var(--gui2-font-family-mono);
}
.gui2-gallery-intro {
  margin-left: 52px;
  max-width: 76ch;
}
.gui2-gallery-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(292px, 1fr));
  gap: 18px;
  margin-left: 52px;
}
.gui2-gallery-card {
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
  border: 1px solid var(--gui2-color-border-subtle);
  border-radius: var(--gui2-radius-lg);
  background: var(--gui2-color-surface-panel);
  color: inherit;
  text-decoration: none;
  transition: transform 150ms ease, border-color 150ms ease, box-shadow 150ms ease;
}
.gui2-gallery-card:hover {
  transform: translateY(-3px);
  border-color: var(--gui2-color-text-primary);
  box-shadow: var(--gui2-shadow-panel);
  text-decoration: none;
}
.gui2-gallery-thumb {
  position: relative;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  align-items: center;
  justify-items: center;
  min-height: 132px;
  padding: 18px;
  border-bottom: 1px solid var(--gui2-color-border-subtle);
  background: var(--gui2-color-surface-raised);
}
.gui2-gallery-thumb i,
.gui2-gallery-thumb b,
.gui2-gallery-thumb em {
  display: block;
  width: 100%;
  border: 2px solid var(--gui2-color-text-secondary);
  border-radius: var(--gui2-radius-sm);
}
.gui2-gallery-thumb i {
  height: 52px;
  background: var(--gui2-color-surface-panel);
}
.gui2-gallery-thumb b {
  height: 70px;
  background: color-mix(in srgb, var(--gui2-color-accent-warning) 22%, var(--gui2-color-surface-panel));
}
.gui2-gallery-thumb em {
  height: 46px;
  border-radius: 999px;
  background: transparent;
  border-color: var(--gui2-color-accent-primary);
}
.gui2-gallery-card:hover .gui2-gallery-thumb {
  background: color-mix(in srgb, var(--gui2-color-accent-warning) 16%, var(--gui2-color-surface-raised));
}
.gui2-gallery-card-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 9px;
  padding: 17px 18px 15px;
}
.gui2-gallery-card-body h3 {
  font-family: var(--gui2-font-family-serif, ui-serif, Georgia, "Times New Roman", Times, serif);
  font-weight: 520;
  font-size: 20px;
}
.gui2-gallery-card-body p {
  flex: 1;
  font-size: 13.5px;
}
.gui2-gallery-file {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: auto;
  padding-top: 11px;
  border-top: 1px solid var(--gui2-color-surface-raised);
  color: var(--gui2-color-text-secondary);
  font: 500 11px/1.35 var(--gui2-font-family-mono);
}
.gui2-gallery-card:hover .gui2-gallery-file {
  color: var(--gui2-color-accent-primary);
}
@media (max-width: 760px) {
  .gui2-split { grid-template-columns: 1fr; }
  .gui2-shell { padding: 14px; }
  .gui2-hero-editorial { grid-template-columns: 1fr; }
  .gui2-hero-figure { max-width: 360px; }
  .gui2-gallery-intro, .gui2-gallery-grid { margin-left: 0; }
}
""".strip()
    )
