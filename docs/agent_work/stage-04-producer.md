# Stage 04 Producer Work

## Scope

- 本阶段目标：实现论文图片提取模块。
- 本阶段不做：`paper_knowledge.json` schema、数据库写入、LLM 调用。

## Changes

- 新增文件：`src/image_extractor.py`、`tests/test_image_extractor.py`。
- 关键实现：本地 PDF 图片提取、arXiv 源码优先、PDF 回退、页面渲染 fallback、`images/index.md`、结构化图片记录。

## Verification

- `conda run -n paperwiki python -m pytest tests/test_image_extractor.py -q`
- `conda run -n paperwiki python -m pytest tests -q`
- 使用样例 PDF 手动提取到 19 条图片记录。

## Handoff Notes

- arXiv 网络行为用 fake downloader 测试，真实网络不是阶段 4 的必需验收。
- 图片记录可供阶段 5 转换进 `paper_knowledge.json`。

