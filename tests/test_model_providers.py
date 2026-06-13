from __future__ import annotations

import json
from urllib import error

import pytest

from web_gui_mcp.compiler.local_model import compile_artifact
from web_gui_mcp.compiler.model_providers import (
    ModelCompileError,
    OllamaProvider,
    OpenAIProvider,
    get_ollama_model_status,
    pull_ollama_model,
)
from web_gui_mcp.design_system.store import DesignSystemStore
from web_gui_mcp.design_system.summary import summarize_design_system
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.model import RendererModelConfig


class FakeResponse:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


def _spec() -> ArtifactSpec:
    return ArtifactSpec.model_validate(
        {
            "v": "0.3",
            "artifact": "implementation_plan",
            "title": "Studio Compiler",
            "sections": [{"kind": "summary", "items": [{"label": "A", "value": "B"}]}],
        }
    )


def _compiler_inputs() -> tuple[ArtifactSpec, object, object]:
    spec = _spec()
    store = DesignSystemStore()
    selection = DesignSystemSelection()
    pack = store.get(selection.pack_id)
    return spec, summarize_design_system(pack), selection


def _valid_compiler_output_json() -> str:
    return json.dumps(
        {
            "strategy": {
                "layout_intent": "summary-first",
                "primary_regions": ["hero", "summary"],
                "omitted": [],
                "notes": ["test"],
            },
            "view_tree": {
                "root": {
                    "type": "page",
                    "children": [
                        {"type": "hero", "bind": "/"},
                        {
                            "type": "section",
                            "bind": "/sections/0",
                            "children": [{"type": "summary_strip", "bind": "/sections/0"}],
                        },
                    ],
                }
            },
        }
    )


def _valid_compiler_response() -> dict[str, str]:
    return {
        "response": _valid_compiler_output_json()
    }


def test_ollama_model_status_installed_and_missing(monkeypatch) -> None:
    def installed_urlopen(req, timeout=0):
        url = req if isinstance(req, str) else req.full_url
        assert url.endswith("/api/tags")
        return FakeResponse({"models": [{"name": "qwen2.5-coder:14b"}]})

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", installed_urlopen)
    installed = get_ollama_model_status(RendererModelConfig(provider="ollama", model="qwen2.5-coder:14b"))
    assert installed.reachable is True
    assert installed.installed is True

    def missing_urlopen(req, timeout=0):
        url = req if isinstance(req, str) else req.full_url
        if url.endswith("/api/tags"):
            return FakeResponse({"models": []})
        raise error.URLError("missing")

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", missing_urlopen)
    missing = get_ollama_model_status(RendererModelConfig(provider="ollama", model="qwen2.5-coder:14b"))
    assert missing.reachable is True
    assert missing.installed is False


def test_ollama_pull_success(monkeypatch) -> None:
    def fake_urlopen(req, timeout=0):
        assert req.full_url.endswith("/api/pull")
        return FakeResponse({"status": "success"})

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", fake_urlopen)
    assert pull_ollama_model(RendererModelConfig(provider="ollama", model="qwen2.5-coder:14b"))["status"] == "success"


def test_ollama_generation_success(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_urlopen(req, timeout=0):
        url = req if isinstance(req, str) else req.full_url
        if url.endswith("/api/tags"):
            return FakeResponse({"models": [{"name": "qwen2.5-coder:14b"}]})
        if url.endswith("/api/generate"):
            captured["payload"] = json.loads(req.data.decode("utf-8"))
            return FakeResponse(_valid_compiler_response())
        raise AssertionError(url)

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", fake_urlopen)
    spec, summary, _selection = _compiler_inputs()
    output = OllamaProvider(RendererModelConfig(provider="ollama", model="qwen2.5-coder:14b")).generate_compiler_output(
        artifact_spec=spec,
        design_system_summary=summary,
        quality="studio",
    )
    assert output.strategy.layout_intent == "summary-first"
    assert output.view_tree.root.type == "page"
    assert "render_plan" not in captured["payload"]["prompt"]  # type: ignore[index]


def test_invalid_ollama_output_repairs_once(monkeypatch) -> None:
    calls = {"generate": 0}

    def fake_urlopen(req, timeout=0):
        url = req if isinstance(req, str) else req.full_url
        if url.endswith("/api/tags"):
            return FakeResponse({"models": [{"name": "qwen2.5-coder:14b"}]})
        if url.endswith("/api/generate"):
            calls["generate"] += 1
            if calls["generate"] == 1:
                return FakeResponse({"response": "not json"})
            return FakeResponse(_valid_compiler_response())
        raise AssertionError(url)

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", fake_urlopen)
    spec, summary, _selection = _compiler_inputs()
    output = OllamaProvider(RendererModelConfig(provider="ollama", model="qwen2.5-coder:14b")).generate_compiler_output(
        artifact_spec=spec,
        design_system_summary=summary,
        quality="studio",
    )
    assert output.view_tree.root.type == "page"
    assert calls["generate"] == 2


def test_invalid_ollama_output_fails_closed(monkeypatch) -> None:
    def fake_urlopen(req, timeout=0):
        url = req if isinstance(req, str) else req.full_url
        if url.endswith("/api/tags"):
            return FakeResponse({"models": [{"name": "qwen2.5-coder:14b"}]})
        if url.endswith("/api/generate"):
            return FakeResponse({"response": "not json"})
        raise AssertionError(url)

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", fake_urlopen)
    spec, summary, _selection = _compiler_inputs()
    with pytest.raises(ModelCompileError):
        OllamaProvider(RendererModelConfig(provider="ollama", model="qwen2.5-coder:14b")).generate_compiler_output(
            artifact_spec=spec,
            design_system_summary=summary,
            quality="studio",
        )


def test_unreachable_ollama_fails_closed(monkeypatch) -> None:
    def fake_urlopen(req, timeout=0):
        raise error.URLError("offline")

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", fake_urlopen)
    store = DesignSystemStore()
    selection = DesignSystemSelection()
    pack = store.get(selection.pack_id)
    with pytest.raises(ModelCompileError):
        compile_artifact(
            spec=_spec(),
            pack=pack,
            selection=selection,
            model_config=RendererModelConfig(provider="ollama"),
        )


def test_openai_generation_success(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_urlopen(req, timeout=0):
        captured["url"] = req.full_url
        captured["headers"] = dict(req.header_items())
        captured["payload"] = json.loads(req.data.decode("utf-8"))
        return FakeResponse(
            {
                "choices": [
                    {
                        "message": {
                            "content": _valid_compiler_output_json()
                        }
                    }
                ]
            }
        )

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", fake_urlopen)
    spec, summary, _selection = _compiler_inputs()
    output = OpenAIProvider(RendererModelConfig(provider="openai")).generate_compiler_output(
        artifact_spec=spec,
        design_system_summary=summary,
        quality="studio",
    )
    assert output.view_tree.root.type == "page"
    assert output.strategy.layout_intent == "summary-first"
    assert captured["url"] == "https://api.openai.com/v1/chat/completions"
    assert captured["payload"]["model"] == "gpt-5.5"  # type: ignore[index]
    assert captured["payload"]["reasoning_effort"] == "medium"  # type: ignore[index]
    prompt = captured["payload"]["messages"][1]["content"]  # type: ignore[index]
    assert "render_plan" not in prompt


def test_invalid_openai_output_repairs_once(monkeypatch) -> None:
    calls = {"generate": 0}

    def fake_urlopen(req, timeout=0):
        calls["generate"] += 1
        if calls["generate"] == 1:
            return FakeResponse({"choices": [{"message": {"content": "not json"}}]})
        return FakeResponse(
            {
                "choices": [
                    {
                        "message": {
                            "content": _valid_compiler_output_json()
                        }
                    }
                ]
            }
        )

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", fake_urlopen)
    spec, summary, _selection = _compiler_inputs()
    output = OpenAIProvider(RendererModelConfig(provider="openai")).generate_compiler_output(
        artifact_spec=spec,
        design_system_summary=summary,
        quality="studio",
    )
    assert output.view_tree.root.type == "page"
    assert calls["generate"] == 2


def test_invalid_openai_output_fails_closed(monkeypatch) -> None:
    def fake_urlopen(req, timeout=0):
        return FakeResponse({"choices": [{"message": {"content": "not json"}}]})

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", fake_urlopen)
    spec, summary, _selection = _compiler_inputs()
    with pytest.raises(ModelCompileError):
        OpenAIProvider(RendererModelConfig(provider="openai")).generate_compiler_output(
            artifact_spec=spec,
            design_system_summary=summary,
            quality="studio",
        )


def test_openai_missing_key_fails_closed(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    spec, summary, _selection = _compiler_inputs()
    with pytest.raises(ModelCompileError):
        OpenAIProvider(RendererModelConfig(provider="openai", env_file=None)).generate_compiler_output(
            artifact_spec=spec,
            design_system_summary=summary,
            quality="studio",
        )
