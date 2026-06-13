from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Protocol
from urllib import error, request

from pydantic import ValidationError

from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.compiler import CompilerOutput, CompilerStrategy
from web_gui_mcp.schema.design_system import DesignSystemSummary
from web_gui_mcp.schema.model import (
    DEFAULT_OLLAMA_STUDIO_MODEL,
    DEFAULT_OPENAI_STUDIO_MODEL,
    RendererModelConfig,
)
from web_gui_mcp.schema.view_tree import ViewNode, ViewTree


class ModelCompileError(RuntimeError):
    """Raised when studio model compilation cannot produce valid CompilerOutput."""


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
    def generate_compiler_output(
        self,
        *,
        artifact_spec: ArtifactSpec,
        design_system_summary: DesignSystemSummary,
        quality: str,
    ) -> CompilerOutput: ...


class StubProvider:
    def generate_compiler_output(
        self,
        *,
        artifact_spec: ArtifactSpec,
        design_system_summary: DesignSystemSummary,
        quality: str,
    ) -> CompilerOutput:
        first_section = artifact_spec.sections[0]
        has_board = any(section.kind == "board" for section in artifact_spec.sections)
        section_nodes = [
            ViewNode(
                type="section",
                id=f"stub_section_{index}",
                bind=f"/sections/{index}",
                props={"layout": "board_index" if section.kind == "board" else "stub", "compiled_by": "stub"},
                children=_stub_section_children(section, index),
            )
            for index, section in enumerate(artifact_spec.sections)
        ]
        action_nodes = [ViewNode(type=action.kind, bind=f"/actions/{index}") for index, action in enumerate(artifact_spec.actions)]
        hero_props = {"variant": "editorial_index", "figure": "md_html"} if has_board else {}
        return CompilerOutput(
            strategy=CompilerStrategy(
                layout_intent=f"stub {first_section.kind}-first layout",
                primary_regions=["hero", *[section.kind for section in artifact_spec.sections[:4]], "actions"],
            ),
            view_tree=ViewTree(
                root=ViewNode(
                    type="page",
                    props={
                        "layout": "editorial_gallery" if has_board else "doc_with_sticky_nav",
                        "compiled_by": "stub",
                    },
                    children=[
                        ViewNode(type="hero", bind="/", props=hero_props),
                        ViewNode(type="grid", id="stub_body", children=section_nodes),
                        ViewNode(type="action_bar", id="actions", children=action_nodes),
                    ],
                )
            ),
        )


class OllamaProvider:
    def __init__(self, config: RendererModelConfig) -> None:
        self.config = config

    def generate_compiler_output(
        self,
        *,
        artifact_spec: ArtifactSpec,
        design_system_summary: DesignSystemSummary,
        quality: str,
    ) -> CompilerOutput:
        status = get_ollama_model_status(self.config)
        if not status.reachable:
            raise ModelCompileError(status.message)
        if not status.installed:
            raise ModelCompileError(
                f"Ollama model {self.config.model!r} is not installed. "
                f"Run `ollama pull {self.config.model}` first."
            )
        prompt = _compiler_output_prompt(
            artifact_spec=artifact_spec,
            design_system_summary=design_system_summary,
            quality=quality,
        )
        validation_error = ""
        raw = ""
        for attempt in range(self.config.retry_on_validation_error + 1):
            raw = self._generate(prompt)
            try:
                return CompilerOutput.model_validate(json.loads(_extract_json(raw)))
            except (ValueError, json.JSONDecodeError, ValidationError) as exc:
                validation_error = _compact_error(exc)
                if attempt >= self.config.retry_on_validation_error:
                    break
                prompt = _repair_prompt(
                    artifact_spec=artifact_spec,
                    design_system_summary=design_system_summary,
                    quality=quality,
                    validation_error=validation_error,
                    previous_output=raw,
                )
        raise ModelCompileError(
            "Ollama compiler did not return valid CompilerOutput JSON after repair retry: "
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


class OpenAIProvider:
    def __init__(self, config: RendererModelConfig) -> None:
        self.config = config

    def generate_compiler_output(
        self,
        *,
        artifact_spec: ArtifactSpec,
        design_system_summary: DesignSystemSummary,
        quality: str,
    ) -> CompilerOutput:
        prompt = _compiler_output_prompt(
            artifact_spec=artifact_spec,
            design_system_summary=design_system_summary,
            quality=quality,
        )
        validation_error = ""
        raw = ""
        for attempt in range(self.config.retry_on_validation_error + 1):
            raw = self._generate(prompt)
            try:
                return CompilerOutput.model_validate(json.loads(_extract_json(raw)))
            except (ValueError, json.JSONDecodeError, ValidationError) as exc:
                validation_error = _compact_error(exc)
                if attempt >= self.config.retry_on_validation_error:
                    break
                prompt = _repair_prompt(
                    artifact_spec=artifact_spec,
                    design_system_summary=design_system_summary,
                    quality=quality,
                    validation_error=validation_error,
                    previous_output=raw,
                )
        raise ModelCompileError(
            "OpenAI compiler did not return valid CompilerOutput JSON after repair retry: "
            f"{validation_error}"
        )

    def _generate(self, prompt: str) -> str:
        api_key = _openai_api_key(self.config)
        payload = json.dumps(
            {
                "model": self.config.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You compile semantic artifact specs into compact CompilerOutput JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "response_format": {"type": "json_object"},
                "reasoning_effort": self.config.reasoning_effort,
                "max_completion_tokens": self.config.max_tokens,
            }
        ).encode("utf-8")
        req = request.Request(
            f"{self.config.openai_base_url}/chat/completions",
            data=payload,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=self.config.request_timeout_seconds) as response:
                body = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            message = _openai_error_message(exc)
            raise ModelCompileError(f"OpenAI compiler request failed: {message}") from None
        except (OSError, error.URLError, TimeoutError, json.JSONDecodeError):
            raise ModelCompileError("OpenAI compiler endpoint is unreachable or returned invalid JSON.") from None
        try:
            raw = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise ModelCompileError("OpenAI response did not include message content.") from None
        if not isinstance(raw, str):
            raise ModelCompileError("OpenAI response message content was not a string.")
        return raw


def provider_from_config(config: RendererModelConfig) -> RendererModelProvider:
    provider = config.provider
    if provider == "auto":
        provider = os.getenv("WEB_GUI_RENDERER_PROVIDER", "openai")  # type: ignore[assignment]
    if provider == "stub":
        return StubProvider()
    if provider == "ollama":
        if config.model == DEFAULT_OPENAI_STUDIO_MODEL:
            config = config.model_copy(update={"model": DEFAULT_OLLAMA_STUDIO_MODEL})
        return OllamaProvider(config)
    if provider == "openai":
        if config.model == DEFAULT_OLLAMA_STUDIO_MODEL:
            config = config.model_copy(update={"model": DEFAULT_OPENAI_STUDIO_MODEL})
        return OpenAIProvider(config)
    raise ModelCompileError(f"Unsupported renderer model provider: {provider}")


def get_ollama_model_status(config: RendererModelConfig | None = None) -> OllamaModelStatus:
    config = config or RendererModelConfig(provider="ollama", model=DEFAULT_OLLAMA_STUDIO_MODEL)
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
    config = (config or RendererModelConfig(provider="ollama", model=DEFAULT_OLLAMA_STUDIO_MODEL)).model_copy(
        update={"model": model or DEFAULT_OLLAMA_STUDIO_MODEL}
    )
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


def _compiler_output_prompt(
    *,
    artifact_spec: ArtifactSpec,
    design_system_summary: DesignSystemSummary,
    quality: str,
) -> str:
    return "\n".join(
        [
            "You are a visual artifact compiler.",
            "Output a single valid CompilerOutput JSON object only, shaped as {\"strategy\": {...}, \"view_tree\": {\"root\": {...}}}.",
            "Do not output HTML, CSS, JavaScript, markdown, comments, or prose.",
            "The model may choose composition. The design system controls presentation. The renderer controls implementation and safety.",
            "Use only allowed node types from design_system_summary.allowed_nodes.",
            "Use design_system_summary.component_contracts for node intent, prop conventions, and available variants.",
            "Use bind paths for content. Do not copy section titles, item labels, body text, table rows, code, sources, or action payloads into props.",
            "Allowed bind paths are listed in section_inventory plus /, /actions/N, /sources/N, and /sources.",
            "Props must be compact layout hints only, such as layout, variant, title for synthetic groups, or compiled_by in tests.",
            "Use timeline only when a timeline section exists. Use checklist only for checklist sections. Use summary_strip only for summary sections.",
            "Use source_list only for a source_list section or the top-level /sources list when sources exist.",
            "For library, gallery, or demo-index artifacts with a board section, prefer hero props {\"variant\":\"editorial_index\",\"figure\":\"md_html\"}, section_nav_chips bound to the board section, and gallery_index bound to the board section.",
            "Use gallery_index only for board sections. Board columns become numbered gallery sections; board cards become visual cards.",
            "Do not invent components for unavailable data; omit them and mention the omission compactly in strategy.omitted.",
            "For a polished first screen, prefer a hero bound to /, then model-chosen body composition, then an action_bar when actions exist.",
            "A good section pattern is {\"type\":\"section\",\"bind\":\"/sections/0\",\"children\":[{\"type\":\"summary_strip\",\"bind\":\"/sections/0\"}]}",
            "Render each source section once. Do not repeat the same /sections/N bind in multiple body containers unless using tabs for mutually exclusive views.",
            "Use side_nav only when it helps navigation; leave its children empty so the renderer can generate section links.",
            "Use accordion only for genuinely secondary or optional content, not as a duplicate copy of the main sections.",
            "Never include props named html, inner_html, outer_html, style, css, script, srcdoc, javascript, or event handlers.",
            "view_tree.root must be a page node. Include a hero node and meaningful nested structure for the artifact audience and density.",
            "strategy must stay compact: layout_intent, primary_regions, omitted, and notes only.",
            f"quality: {quality}",
            "section_inventory:",
            json.dumps(_section_inventory(artifact_spec), separators=(",", ":")),
            "design_system_summary:",
            design_system_summary.model_dump_json(),
            "artifact_spec:",
            artifact_spec.model_dump_json(by_alias=True, exclude={"render_plan"}),
        ]
    )


def _repair_prompt(
    *,
    artifact_spec: ArtifactSpec,
    design_system_summary: DesignSystemSummary,
    quality: str,
    validation_error: str,
    previous_output: str,
) -> str:
    return "\n".join(
        [
            _compiler_output_prompt(
                artifact_spec=artifact_spec,
                design_system_summary=design_system_summary,
                quality=quality,
            ),
            "Previous output failed validation. Return a corrected CompilerOutput JSON object only.",
            "validation_error:",
            validation_error,
            "previous_output:",
            previous_output[:4000],
        ]
    )


def _section_inventory(artifact_spec: ArtifactSpec) -> list[dict[str, object]]:
    inventory: list[dict[str, object]] = []
    for index, section in enumerate(artifact_spec.sections):
        entry: dict[str, object] = {
            "path": f"/sections/{index}",
            "kind": section.kind,
        }
        title = getattr(section, "title", None)
        if isinstance(title, str) and title:
            entry["title"] = title
        data_count = _section_data_count(section)
        if data_count is not None:
            entry["data_count"] = data_count
        inventory.append(entry)
    if artifact_spec.sources:
        inventory.append({"path": "/sources", "kind": "source_list", "data_count": len(artifact_spec.sources)})
    if artifact_spec.actions:
        inventory.extend(
            {"path": f"/actions/{index}", "kind": action.kind}
            for index, action in enumerate(artifact_spec.actions)
        )
    return inventory


def _section_data_count(section: object) -> int | None:
    for attr_name in (
        "items",
        "rows",
        "options",
        "cells",
        "events",
        "nodes",
        "files",
        "columns",
        "sources",
    ):
        value = getattr(section, attr_name, None)
        if isinstance(value, list):
            return len(value)
    body = getattr(section, "body", None)
    if isinstance(body, str):
        return 1 if body.strip() else 0
    code = getattr(section, "code", None)
    if isinstance(code, str):
        return 1 if code.strip() else 0
    return None


def _node_type_for_section(section: object) -> str:
    if _section_data_count(section) == 0:
        return "panel"
    section_kind = getattr(section, "kind", None)
    return {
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
        "board": "gallery_index",
        "source_list": "source_list",
    }.get(section_kind, "panel")


def _stub_section_children(section: object, index: int) -> list[ViewNode]:
    bind = f"/sections/{index}"
    if getattr(section, "kind", None) == "board":
        return [
            ViewNode(type="section_nav_chips", bind=bind),
            ViewNode(type="gallery_index", bind=bind, props={"layout": "numbered_sections"}),
        ]
    return [ViewNode(type=_node_type_for_section(section), bind=bind)]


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


def _openai_api_key(config: RendererModelConfig) -> str:
    env_value = os.getenv(config.api_key_env)
    if env_value:
        return env_value
    if config.env_file:
        try:
            with open(config.env_file, encoding="utf-8") as env_file:
                for line in env_file:
                    stripped = line.strip()
                    if not stripped or stripped.startswith("#") or "=" not in stripped:
                        continue
                    key, value = stripped.split("=", 1)
                    if key == config.api_key_env:
                        cleaned = value.strip().strip("\"'")
                        if cleaned:
                            return cleaned
        except OSError:
            pass
    raise ModelCompileError(f"Missing {config.api_key_env} for OpenAI compiler.")


def _openai_error_message(exc: error.HTTPError) -> str:
    try:
        body = json.loads(exc.read().decode("utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return f"HTTP {exc.code}"
    message = body.get("error", {}).get("message") if isinstance(body, dict) else None
    return f"HTTP {exc.code}: {message or 'unknown error'}"
