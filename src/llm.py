from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from src.config import load_config
from src.prompts import SUMMARY_SECTIONS, SUMMARY_SYSTEM_PROMPT, build_summary_prompt


@dataclass(frozen=True)
class DeepSeekMessage:
    role: str
    content: str

    def to_dict(self) -> dict[str, str]:
        return {"role": self.role, "content": self.content}


def _message_to_dict(message: DeepSeekMessage | dict[str, Any]) -> dict[str, Any]:
    if isinstance(message, DeepSeekMessage):
        return message.to_dict()
    return dict(message)


def get_deepseek_client() -> Any:
    config = load_config()
    if not config.deepseek_api_key:
        raise RuntimeError("DEEPSEEK_API_KEY is required to call DeepSeek")

    try:
        from openai import OpenAI
    except ImportError as exc:  # pragma: no cover - dependency is declared in requirements.
        raise RuntimeError("openai package is required to call DeepSeek") from exc

    return OpenAI(api_key=config.deepseek_api_key, base_url=config.deepseek_base_url)


def call_deepseek(
    messages: Sequence[DeepSeekMessage | dict[str, Any]],
    *,
    tools: Sequence[dict[str, Any]] | None = None,
    stream: bool = False,
    effort: str | None = None,
    client: Any | None = None,
    model: str | None = None,
) -> Any:
    config = load_config()
    active_client = client if client is not None else get_deepseek_client()
    kwargs: dict[str, Any] = {
        "model": model or os.getenv("DEEPSEEK_MODEL", config.deepseek_model),
        "messages": [_message_to_dict(message) for message in messages],
        "reasoning_effort": effort or os.getenv(
            "DEEPSEEK_REASONING_EFFORT", config.deepseek_reasoning_effort
        ),
        "extra_body": {"thinking": {"type": "enabled"}},
        "stream": stream,
    }
    if tools is not None:
        kwargs["tools"] = list(tools)

    return active_client.chat.completions.create(**kwargs)


def extract_message_content(response: Any) -> str:
    if isinstance(response, str):
        return response

    if isinstance(response, dict):
        return str(response["choices"][0]["message"].get("content") or "")

    choices = getattr(response, "choices", None)
    if not choices:
        return ""
    message = getattr(choices[0], "message", None)
    if message is None:
        return ""
    return str(getattr(message, "content", "") or "")


def _ensure_summary_sections(summary: str) -> str:
    normalized = (summary or "").strip()
    missing = [section for section in SUMMARY_SECTIONS if section not in normalized]
    if not missing:
        return normalized

    additions = [normalized] if normalized else []
    for index, section in enumerate(SUMMARY_SECTIONS, start=1):
        if section in normalized:
            continue
        additions.append(f"{index}. {section}\n原文未提供充分信息。")
    return "\n\n".join(additions).strip()


def summarize_paper_text(
    text: str,
    *,
    llm_callable: Callable[[list[dict[str, str]]], Any] | None = None,
) -> str:
    messages = [
        {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
        {"role": "user", "content": build_summary_prompt(text)},
    ]

    if llm_callable is None:
        response = call_deepseek(messages)
    else:
        response = llm_callable(messages)

    return _ensure_summary_sections(extract_message_content(response))
