# Stage 04 Report

## Status

- 阶段：阶段 4，论文图片提取模块。
- 大阶段：大阶段 A，开发初期。
- Reviewer 结论：`APPROVED`

## Completed Features

- 实现本地 PDF 图片提取。
- 实现 arXiv 源码优先和 PDF 回退逻辑。
- 生成图片索引 `images/index.md`。
- 返回结构化图片记录：path、source、image_type、caption、created_at。
- 修复远程 tar 源码包解压路径安全问题。

## Verification

- `conda run -n paperwiki python -m pytest tests -q`
- 样例 PDF 手动提取到 19 条图片记录。

## Remaining Work

- 已完成阶段：1-4。
- 剩余阶段：5-16。

## Next Stage Adjustment

- 下一阶段：阶段 5，结构化知识 JSON。
- 调整后的验收要求：先定义和校验 JSON schema，不写数据库；必须能消费阶段 4 图片记录；缺少必填字段要有明确错误；无证据的 LLM 推断必须进入 draft。

