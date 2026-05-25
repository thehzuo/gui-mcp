from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

DEFAULT_OPENAI_STUDIO_MODEL = "gpt-5.5"
DEFAULT_OLLAMA_STUDIO_MODEL = "qwen2.5-coder:14b"
DEFAULT_STUDIO_MODEL = DEFAULT_OPENAI_STUDIO_MODEL


class RendererModelConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["auto", "stub", "ollama", "openai"] = "auto"
    endpoint: str = Field(default="http://127.0.0.1:11434", max_length=300)
    model: str = Field(default=DEFAULT_STUDIO_MODEL, max_length=120)
    openai_base_url: str = Field(default="https://api.openai.com/v1", max_length=300)
    api_key_env: str = Field(default="OPENAI_API_KEY", max_length=120)
    env_file: str | None = Field(default=".env.local", max_length=260)
    reasoning_effort: Literal["minimal", "low", "medium", "high"] = "medium"
    max_tokens: int = Field(default=4_000, ge=256, le=16_000)
    temperature: float = Field(default=0.15, ge=0, le=2)
    context_window: int = Field(default=8_192, ge=2_048, le=262_144)
    request_timeout_seconds: int = Field(default=240, ge=1, le=600)
    retry_on_validation_error: int = Field(default=1, ge=0, le=2)

    @field_validator("endpoint")
    @classmethod
    def validate_endpoint(cls, value: str) -> str:
        if not value.startswith(("http://127.0.0.1", "http://localhost", "http://[::1]")):
            raise ValueError("Renderer model endpoint must be local.")
        return value.rstrip("/")

    @field_validator("openai_base_url")
    @classmethod
    def validate_openai_base_url(cls, value: str) -> str:
        if not value.startswith("https://api.openai.com/"):
            raise ValueError("OpenAI base URL must be the official OpenAI API host.")
        return value.rstrip("/")
