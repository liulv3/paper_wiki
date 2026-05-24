from __future__ import annotations

from collections.abc import Sequence


SUMMARY_SECTIONS: tuple[str, ...] = (
    "研究背景",
    "解决的问题",
    "核心方法",
    "实验与结果",
    "局限性",
    "未来工作",
    "对相关方向学生的启发",
)

SUMMARY_SYSTEM_PROMPT = (
    "你是严谨的论文阅读助手。只基于用户提供的论文文本进行总结；"
    "如果文本中没有足够证据，请明确写出“原文未提供充分信息”。"
)


def _join_chunk_text(chunks: Sequence[object]) -> str:
    parts: list[str] = []
    for chunk in chunks:
        text = getattr(chunk, "text", str(chunk)).strip()
        if text:
            parts.append(text)
    return "\n\n".join(parts)


def build_summary_prompt(chunks_or_text: str | Sequence[object]) -> str:
    if isinstance(chunks_or_text, str):
        paper_text = chunks_or_text.strip()
    else:
        paper_text = _join_chunk_text(chunks_or_text)

    section_lines = "\n".join(
        f"{index}. {section}" for index, section in enumerate(SUMMARY_SECTIONS, start=1)
    )

    return f"""请用中文总结下面这篇论文，并严格使用固定结构输出。

固定结构：
{section_lines}

要求：
- 每个部分都必须出现，标题必须与固定结构一致。
- 内容要面向研究生阅读论文和寻找后续研究方向。
- 避免编造论文没有提供的信息。

论文文本：
{paper_text}
"""
