from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import requests


DEFAULT_API_URL = "http://localhost:11434"
DEFAULT_MODEL = "gemma4:e4b"
THINKING_TOKEN = "<|think|>"


class OllamaError(RuntimeError):
    """Raised when the local Ollama service cannot satisfy a request."""


@dataclass
class ChatSettings:
    model: str = DEFAULT_MODEL
    temperature: float = 0.7
    num_ctx: int = 8192
    keep_alive: str = "30m"
    request_timeout: int = 600
    enable_thinking: bool = True


@dataclass
class ChatResponse:
    content: str
    thinking: str = ""


class OllamaGemmaClient:
    def __init__(self, base_url: str = DEFAULT_API_URL) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()

    def version(self) -> str:
        data = self._get_json("/api/version")
        return str(data.get("version", "unknown"))

    def list_models(self) -> list[str]:
        data = self._get_json("/api/tags")
        models = data.get("models", [])
        return [item.get("name", "") for item in models if item.get("name")]

    def chat(
        self, messages: Iterable[dict[str, str]], settings: ChatSettings
    ) -> ChatResponse:
        payload = {
            "model": settings.model,
            "messages": list(messages),
            "stream": False,
            "keep_alive": settings.keep_alive,
            "think": settings.enable_thinking,
            "options": {
                "temperature": settings.temperature,
                "num_ctx": settings.num_ctx,
            },
        }
        data = self._post_json("/api/chat", payload, timeout=settings.request_timeout)
        message = data.get("message") or {}
        content = message.get("content")
        if not content:
            raise OllamaError("Ollama returned an empty response.")
        return ChatResponse(
            content=str(content).strip(),
            thinking=str(message.get("thinking") or "").strip(),
        )

    def _get_json(self, path: str) -> dict:
        url = f"{self.base_url}{path}"
        try:
            response = self.session.get(url, timeout=20)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise OllamaError(
                f"Could not reach Ollama at {url}. Make sure the desktop app or server is running."
            ) from exc
        return response.json()

    def _post_json(self, path: str, payload: dict, timeout: int) -> dict:
        url = f"{self.base_url}{path}"
        try:
            response = self.session.post(url, json=payload, timeout=timeout)
            response.raise_for_status()
        except requests.HTTPError as exc:
            body = exc.response.text if exc.response is not None else ""
            raise OllamaError(
                f"Ollama API returned an error for {path}: {body or exc}"
            ) from exc
        except requests.RequestException as exc:
            raise OllamaError(
                f"Could not reach Ollama at {url}. Make sure the desktop app or server is running."
            ) from exc
        return response.json()


def build_messages(
    system_prompt: str,
    history: Iterable[dict[str, str]],
    user_prompt: str,
    enable_thinking: bool = True,
) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = []
    system_prompt = prepare_system_prompt(system_prompt, enable_thinking)
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.extend(history)
    messages.append({"role": "user", "content": user_prompt})
    return messages


def prepare_system_prompt(system_prompt: str, enable_thinking: bool) -> str:
    prompt = system_prompt.strip()
    if enable_thinking:
        if not prompt:
            return THINKING_TOKEN
        if prompt.startswith(THINKING_TOKEN):
            return prompt
        return f"{THINKING_TOKEN}\n{prompt}"
    if prompt.startswith(THINKING_TOKEN):
        prompt = prompt[len(THINKING_TOKEN) :].lstrip()
    return prompt
