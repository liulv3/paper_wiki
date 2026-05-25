# Stage 02 Producer Work

## Scope

- 本阶段目标：实现 PDF 文本解析。
- 本阶段不做：文本总结、图片提取、数据库写入。

## Changes

- 新增文件：`src/pdf_loader.py`、`tests/test_pdf_loader.py`。
- 关键实现：用 PyMuPDF 逐页提取文本，返回全文和带 page metadata 的文本段。

## Verification

- `conda run -n paperwiki python -m pytest tests/test_pdf_loader.py -q`
- `conda run -n paperwiki python -m pytest tests -q`
- 使用样例 PDF 手动确认可提取 9 页文本。

## Handoff Notes

- 空白页或扫描页会抛出明确错误。
- 后续阶段可直接消费 `LoadedPdf.full_text` 和 `LoadedPdf.segments`。

