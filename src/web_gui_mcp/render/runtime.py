from __future__ import annotations


def render_runtime_js() -> str:
    return r"""
(() => {
  const stateEl = document.getElementById("artifact-state");
  const readState = () => {
    try { return JSON.parse(stateEl ? stateEl.textContent : "{}"); }
    catch { return {}; }
  };
  const copyText = async (text) => {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
    }
  };
  document.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-gui2-action]");
    if (!button) return;
    const action = button.getAttribute("data-gui2-action");
    const payload = button.getAttribute("data-gui2-payload");
    if (action === "copy-json" || action === "export-json") {
      await copyText(JSON.stringify(readState(), null, 2));
    } else if (payload) {
      await copyText(JSON.parse(payload));
    }
    button.setAttribute("data-copied", "true");
    setTimeout(() => button.removeAttribute("data-copied"), 900);
  });
  document.addEventListener("click", (event) => {
    const tab = event.target.closest("[data-gui2-tab]");
    if (!tab) return;
    const root = tab.closest("[data-gui2-tabs]");
    const target = tab.getAttribute("data-gui2-tab");
    root.querySelectorAll("[data-gui2-tab]").forEach((item) => {
      item.setAttribute("aria-selected", item === tab ? "true" : "false");
    });
    root.querySelectorAll("[data-gui2-panel]").forEach((panel) => {
      panel.hidden = panel.getAttribute("data-gui2-panel") !== target;
    });
  });
})();
""".strip()


def render_runtime_tag(include_runtime: bool = True) -> str:
    return f"<script>{render_runtime_js()}</script>" if include_runtime else ""
