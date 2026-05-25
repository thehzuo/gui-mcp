from __future__ import annotations

import json
from urllib import error

import pytest

from web_gui_mcp.compiler.deterministic import deterministic_render_plan
from web_gui_mcp.compiler.local_model import compile_artifact
from web_gui_mcp.compiler.model_providers import (
    ModelCompileError,
    OllamaProvider,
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
    return spec, summarize_design_system(pack), deterministic_render_plan(spec, pack, selection)


def _valid_view_tree_response() -> dict[str, str]:
    return {
        "response": json.dumps(
            {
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
            }
        )
    }


def test_ollama_model_status_installed_and_missing(monkeypatch) -> None:
    def installed_urlopen(req, timeout=0):
        url = req if isinstance(req, str) else req.full_url
        assert url.endswith("/api/tags")
        return FakeResponse({"models": [{"name": "qwen2.5-coder:14b"}]})

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", installed_urlopen)
    installed = get_ollama_model_status(RendererModelConfig())
    assert installed.reachable is True
    assert installed.installed is True

    def missing_urlopen(req, timeout=0):
        url = req if isinstance(req, str) else req.full_url
        if url.endswith("/api/tags"):
            return FakeResponse({"models": []})
        raise error.URLError("missing")

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", missing_urlopen)
    missing = get_ollama_model_status(RendererModelConfig())
    assert missing.reachable is True
    assert missing.installed is False


def test_ollama_pull_success(monkeypatch) -> None:
    def fake_urlopen(req, timeout=0):
        assert req.full_url.endswith("/api/pull")
        return FakeResponse({"status": "success"})

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", fake_urlopen)
    assert pull_ollama_model(RendererModelConfig())["status"] == "success"


def test_ollama_generation_success(monkeypatch) -> None:
    def fake_urlopen(req, timeout=0):
        url = req if isinstance(req, str) else req.full_url
        if url.endswith("/api/tags"):
            return FakeResponse({"models": [{"name": "qwen2.5-coder:14b"}]})
        if url.endswith("/api/generate"):
            return FakeResponse(_valid_view_tree_response())
        raise AssertionError(url)

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", fake_urlopen)
    spec, summary, render_plan = _compiler_inputs()
    tree = OllamaProvider(RendererModelConfig()).generate_view_tree(
        artifact_spec=spec,
        design_system_summary=summary,
        render_plan=render_plan,
        quality="studio",
    )
    assert tree.root.type == "page"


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
            return FakeResponse(_valid_view_tree_response())
        raise AssertionError(url)

    monkeypatch.setattr("web_gui_mcp.compiler.model_providers.request.urlopen", fake_urlopen)
    spec, summary, render_plan = _compiler_inputs()
    tree = OllamaProvider(RendererModelConfig()).generate_view_tree(
        artifact_spec=spec,
        design_system_summary=summary,
        render_plan=render_plan,
        quality="studio",
    )
    assert tree.root.type == "page"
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
    spec, summary, render_plan = _compiler_inputs()
    with pytest.raises(ModelCompileError):
        OllamaProvider(RendererModelConfig()).generate_view_tree(
            artifact_spec=spec,
            design_system_summary=summary,
            render_plan=render_plan,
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
