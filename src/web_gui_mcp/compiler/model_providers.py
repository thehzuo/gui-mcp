from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Protocol
from urllib import error, request

from pydantic import ValidationError

from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemSummary
from web_gui_mcp.schema.model import DEFAULT_STUDIO_MODEL, RendererModelConfig
from web_gui_mcp.schema.render_plan import RenderPlan
from web_gui_mcp.schema.view_tree import ViewNode, ViewTree


class ModelCompileError(RuntimeError):
    """Raised when studio model compilation cannot produce a valid ViewTree."""


@dataclass(frozen=True)
class OllamaModelStatus:
    provider: str
    endpoint: str
    model: str
    reachable: bool
    installed: bool
    available_models: list[str]
    message: str


class RendererModelProvider(Protocol):
    def generate_view_tree(
        self,
        *,
        artifact_spec: ArtifactSpec,
        design_system_summary: DesignSystemSummary,
        render_plan: RenderPlan,
        quality: str,
    ) -> ViewTree: ...


class StubProvider:
    def generate_view_tree(
        self,
        *,
        artifact_spec: ArtifactSpec,
        design_system_summary: DesignSystemSummary,
        render_plan: RenderPlan,
        quality: str,
    ) -> ViewTree:
        first_child = ViewNode(
            type="section",
            id="stub_summary",
            bind="/sections/0",
            props={"compiled_by": "stub"},
            children=[ViewNode(type="summary_strip", bind="/sections/0")],
        )
        return ViewTree(
            root=ViewNode(
                type="page",
                props={"layout": render_plan.layout, "compiled_by": "stub"},
                children=[
                    ViewNode(type="hero", bind="/"),
                    ViewNode(type="grid", id="stub_body", children=[first_child]),
                    ViewNode(type="action_bar", id="actions"),
                ],
            )
        )


class OllamaProvider:
    def __init__(self, config: RendererModelConfig) -> None:
        self.config = config

    def generate_view_tree(
        self,
        *,
        artifact_spec: ArtifactSpec,
        design_system_summary: DesignSystemSummary,
        render_plan: RenderPlan,
        quality: str,
    ) -> ViewTree:
        status = get_ollama_model_status(self.config)
        if not status.reachable:
            raise ModelCompileError(status.message)
        if not status.installed:
            raise ModelCompileError(
                f"Ollama model {self.config.model!r} is not installed. "
                f"Run `ollama pull {self.config.model}` first."
            )
        prompt = _view_tree_prompt(
            artifact_spec=artifact_spec,
            design_system_summary=design_system_summary,
            render_plan=render_plan,
            quality=quality,
        )
        validation_error = ""
        raw = ""
        for attempt in range(self.config.retry_on_validation_error + 1):
            raw = self._generate(prompt)
            try:
                return ViewTree.model_validate(json.loads(_extract_json(raw)))
            except (ValueError, json.JSONDecodeError, ValidationError) as exc:
                validation_error = _compact_error(exc)
                if attempt >= self.config.retry_on_validation_error:
                    break
                prompt = _repair_prompt(
                    artifact_spec=artifact_spec,
                    design_system_summary=design_system_summary,
                    render_plan=render_plan,
                    quality=quality,
                    validation_error=validation_error,
                    previous_output=raw,
                )
        raise ModelCompileError(
            "Ollama compiler did not return valid ViewTree JSON after repair retry: "
            f"{validation_error}"
        )

    def _generate(self, prompt: str) -> str:
        payload = json.dumps(
            {
                "model": self.config.model,
                "prompt": prompt,
                "format": "json",
                "stream": False,
                "options": {
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens,
                    "num_ctx": self.config.context_window,
                },
            }
        ).encode("utf-8")
        req = request.Request(
            f"{self.config.endpoint}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=self.config.request_timeout_seconds) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (OSError, error.URLError, TimeoutError, json.JSONDecodeError):
            raise ModelCompileError(
                f"Ollama endpoint is unreachable or returned invalid JSON: {self.config.endpoint}"
            ) from None
        raw = body.get("response")
        if not isinstance(raw, str):
            raise ModelCompileError("Ollama response did not include a string `response` field.")
        return raw


def provider_from_config(config: RendererModelConfig) -> RendererModelProvider:
    provider = config.provider
    if provider == "auto":
        provider = os.getenv("WEB_GUI_RENDERER_PROVIDER", "ollama")  # type: ignore[assignment]
    if provider == "stub":
        return StubProvider()
    if provider == "ollama":
        return OllamaProvider(config)
    raise ModelCompileError(f"Unsupported renderer model provider: {provider}")


def get_ollama_model_status(config: RendererModelConfig | None = None) -> OllamaModelStatus:
    config = config or RendererModelConfig()
    models: list[str] = []
    tags_url = f"{config.endpoint}/api/tags"
    try:
        with request.urlopen(tags_url, timeout=min(config.request_timeout_seconds, 10)) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (OSError, error.URLError, TimeoutError, json.JSONDecodeError):
        return OllamaModelStatus(
            provider="ollama",
            endpoint=config.endpoint,
            model=config.model,
            reachable=False,
            installed=False,
            available_models=[],
            message=f"Ollama is not reachable at {config.endpoint}.",
        )
    for item in body.get("models", []):
        name = item.get("name") if isinstance(item, dict) else None
        if isinstance(name, str):
            models.append(name)
    installed = config.model in models
    if not installed:
        installed = _show_model_exists(config)
    return OllamaModelStatus(
        provider="ollama",
        endpoint=config.endpoint,
        model=config.model,
        reachable=True,
        installed=installed,
        available_models=sorted(models),
        message=(
            f"Ollama model {config.model!r} is installed."
            if installed
            else f"Ollama is reachable but model {config.model!r} is not installed."
        ),
    )


def pull_ollama_model(config: RendererModelConfig | None = None, model: str | None = None) -> dict[str, object]:
    config = (config or RendererModelConfig()).model_copy(update={"model": model or DEFAULT_STUDIO_MODEL})
    payload = json.dumps({"model": config.model, "stream": False}).encode("utf-8")
    req = request.Request(
        f"{config.endpoint}/api/pull",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=max(config.request_timeout_seconds, 600)) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (OSError, error.URLError, TimeoutError, json.JSONDecodeError):
        raise ModelCompileError(
            f"Could not pull Ollama model {config.model!r} from {config.endpoint}."
        ) from None
    return body if isinstance(body, dict) else {"status": str(body)}


def _show_model_exists(config: RendererModelConfig) -> bool:
    payload = json.dumps({"model": config.model}).encode("utf-8")
    req = request.Request(
        f"{config.endpoint}/api/show",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=min(config.request_timeout_seconds, 10)):
            return True
    except (OSError, error.URLError, TimeoutError):
        return False


def _view_tree_prompt(
    *,
    artifact_spec: ArtifactSpec,
    design_system_summary: DesignSystemSummary,
    render_plan: RenderPlan,
    quality: str,
) -> str:
    return "\n".join(
        [
            "You are a visual artifact compiler.",
            "Output a single valid ViewTree JSON object only, shaped as {\"root\": {...}}.",
            "Do not output HTML, CSS, JavaScript, markdown, comments, or prose.",
            "The model may choose composition. The design system controls presentation. The renderer controls implementation and safety.",
            "Use only allowed node types from design_system_summary.allowed_nodes.",
            "Use bind paths for content. Do not copy section titles, item labels, body text, table rows, code, sources, or action payloads into props.",
            "Allowed bind paths include /, /sections/0, /sections/1, /actions/0, and /sources/0.",
            "Props must be compact layout hints only, such as layout, variant, title for synthetic groups, or compiled_by in tests.",
            "A good section pattern is {\"type\":\"section\",\"bind\":\"/sections/0\",\"children\":[{\"type\":\"summary_strip\",\"bind\":\"/sections/0\"}]}",
            "Never include props named html, inner_html, outer_html, style, css, script, srcdoc, javascript, or event handlers.",
            "Root must be a page node. Include a hero node and meaningful nested structure for the artifact audience and density.",
            f"quality: {quality}",
            "render_plan:",
            render_plan.model_dump_json(),
            "design_system_summary:",
            design_system_summary.model_dump_json(),
            "artifact_spec:",
            artifact_spec.model_dump_json(by_alias=True),
        ]
    )


def _repair_prompt(
    *,
    artifact_spec: ArtifactSpec,
    design_system_summary: DesignSystemSummary,
    render_plan: RenderPlan,
    quality: str,
    validation_error: str,
    previous_output: str,
) -> str:
    return "\n".join(
        [
            _view_tree_prompt(
                artifact_spec=artifact_spec,
                design_system_summary=design_system_summary,
                render_plan=render_plan,
                quality=quality,
            ),
            "Previous output failed validation. Return a corrected ViewTree JSON object only.",
            "validation_error:",
            validation_error,
            "previous_output:",
            previous_output[:4000],
        ]
    )


def _extract_json(raw: str) -> str:
    stripped = raw.strip()
    if stripped.startswith("```"):
        lines = [line for line in stripped.splitlines() if not line.strip().startswith("```")]
        stripped = "\n".join(lines).strip()
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("No JSON object found in model output.")
    return stripped[start : end + 1]


def _compact_error(exc: Exception) -> str:
    return str(exc).replace("\n", " ")[:1000]
