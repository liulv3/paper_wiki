# Stage 03 Producer Work

## Scope

- 本阶段目标：实现文本切分、Prompt 和 DeepSeek V4 调用封装，以及固定结构论文总结链。
- 本阶段不做：真实 API 调用验收、图片提取、知识 JSON、数据库写入。

## Changes

- 新增文件：`src/text_splitter.py`、`src/prompts.py`、`src/llm.py`。
- 新增测试：`tests/test_text_splitter.py`、`tests/test_prompts.py`、`tests/test_llm.py`。
- 关键实现：DeepSeek 默认模型 `deepseek-v4-pro`，默认 base URL `https://api.deepseek.com`，默认 `reasoning_effort=high`，启用 thinking 参数。

## Verification

- `conda run -n paperwiki python -m pytest tests -q`
- 使用假 LLM callable 验证样例 PDF 总结包含固定中文章节。

## Handoff Notes

- 测试不依赖真实 DeepSeek API Key。
- 当前公共入口是 `summarize_paper_text(text, llm_callable=...)`。

