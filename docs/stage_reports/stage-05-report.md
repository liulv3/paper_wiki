# Stage 05 Report

## Status

- 阶段：阶段 5，结构化知识 JSON。
- 大阶段：大阶段 A，开发初期。
- Reviewer 结论：`APPROVED`
- 修复闭环次数：1。

## Completed Features

- 实现 `paper_knowledge.json` 的轻量 dataclass schema。
- 支持 metadata、classification、summary、entities、evaluation、images、relations、procedural_candidates。
- 支持 `paper_knowledge.json` 写入前校验和读取后校验。
- 高层语义 summary entry 统一包含 content、confidence、source_type、memory_status、task_type、evidence_refs。
- 支持 text_chunk 和 image 两类 evidence_refs。
- 支持从阶段 4 的 `ExtractedImageRecord` 转换为 JSON image record。
- 无证据的 `llm_inferred` summary entry 会被降为 `draft`。
- 修复 Reviewer 发现的 schema 风险：严格校验 procedural_candidates 和 evidence type。

## Verification

- `conda run -n paperwiki python -m pytest tests/test_knowledge_schema.py -q`
  - `18 passed`
- `conda run -n paperwiki python -m pytest tests -q`
  - `48 passed`

## Large Phase Completion

大阶段 A（开发初期，基础流水线可运行）已经完成，覆盖阶段 1-5。

当前可演示功能：

- 运行项目健康检查，验证 SQLite 和 Chroma 基础可用。
- 输入本地 PDF，提取全文和页码 metadata。
- 使用假 LLM 或真实 DeepSeek 配置生成固定结构中文总结。
- 从本地 PDF 提取候选图片并生成 `images/index.md`。
- 生成并校验 `paper_knowledge.json`，作为后续 SQLite/Chroma 写入的稳定输入。

## Remaining Work

- 已完成阶段：1-5。
- 剩余阶段：6-16，共 11 个阶段。
- 下一个大阶段：大阶段 B，开发中期，长期记忆存储可用。

## Next Stage Adjustment

- 下一阶段：阶段 6，SQLite 结构化论文数据库。
- 调整后的目标：基于阶段 5 的 `paper_knowledge.json` schema，设计并实现 SQLite 表结构和精确过滤接口。
- 调整后的验收要求：
  - 能初始化项目根目录下的 SQLite 数据库。
  - 能创建 papers、paper_topics、paper_methods、paper_datasets、paper_memories、memory_evidence、procedural_memories、memory_conflicts、paper_images 等表。
  - 能从阶段 5 的合法 knowledge dict/PaperKnowledge 写入论文主记录、主题、方法、数据集、图片、语义记忆和证据链。
  - 同一 paper_id 重复写入必须 upsert，不产生重复主记录。
  - 默认记忆查询必须排除 draft、rejected、conflict。
  - 能按 read_status、topic、method、dataset、domain 查询论文。

