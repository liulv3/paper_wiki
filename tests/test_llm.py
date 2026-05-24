from types import SimpleNamespace

import pytest

from src.llm import DeepSeekMessage, call_deepseek, extract_message_content, summarize_paper_text
from src.prompts import SUMMARY_SECTIONS


def test_deepseek_message_converts_to_api_dict():
    message = DeepSeekMessage(role="user", content="hello")

    assert message.to_dict() == {"role": "user", "content": "hello"}


def test_call_deepseek_uses_deepseek_v4_thinking_defaults():
    captured = {}

    class FakeCompletions:
        def create(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))])

    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))

    response = call_deepseek([DeepSeekMessage("user", "hi")], client=fake_client)

    assert extract_message_content(response) == "ok"
    assert captured["model"] == "deepseek-v4-pro"
    assert captured["reasoning_effort"] == "high"
    assert captured["extra_body"] == {"thinking": {"type": "enabled"}}
    assert captured["stream"] is False
    assert captured["messages"] == [{"role": "user", "content": "hi"}]


def test_call_deepseek_requires_api_key_when_creating_real_client(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match="DEEPSEEK_API_KEY"):
        call_deepseek([{"role": "user", "content": "hi"}])


def test_extract_message_content_supports_dict_and_sdk_like_responses():
    dict_response = {"choices": [{"message": {"content": "dict content"}}]}
    sdk_response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="sdk content"))]
    )

    assert extract_message_content(dict_response) == "dict content"
    assert extract_message_content(sdk_response) == "sdk content"


def test_summarize_paper_text_uses_injected_callable_and_returns_fixed_structure():
    def fake_llm(messages):
        prompt = messages[-1]["content"]
        assert "核心方法" in prompt
        return "\n".join(f"{index}. {section}\n测试内容" for index, section in enumerate(SUMMARY_SECTIONS, start=1))

    summary = summarize_paper_text("This paper proposes a memory agent.", llm_callable=fake_llm)

    for section in SUMMARY_SECTIONS:
        assert section in summary
    assert "研究背景" in summary
    assert "解决的问题" in summary
    assert "核心方法" in summary
    assert "未来工作" in summary
