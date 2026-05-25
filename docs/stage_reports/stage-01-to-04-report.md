# Stage 01-04 Report

## Status

- 当前已完成阶段：阶段 1 到阶段 4。
- 当前大阶段：大阶段 A，开发初期，基础流水线可运行。
- Reviewer 结论：
  - 阶段 1：`APPROVED_WITH_ENVIRONMENT_BLOCKERS`
  - 阶段 2：`APPROVED`
  - 阶段 3：`APPROVED`
  - 阶段 4：`APPROVED`

## Completed Features

- 初始化 Python 项目结构、依赖文件、环境变量模板、Streamlit 空页面和存储健康检查。
- SQLite 默认文件路径已按用户要求调整为项目当前目录下的 `paper_memory.sqlite3`。
- 实现 PDF 文本解析，能返回全文和带页码 metadata 的文本段。
- 实现文本切分、DeepSeek V4 调用封装和固定结构中文论文总结链。
- 实现论文图片提取模块，支持本地 PDF、arXiv 源码优先、PDF 回退、图片索引和结构化图片记录。
- arXiv 源码包解压已加入路径穿越防护。

## Verification

- `conda run -n paperwiki python -m pytest tests -q`
  - 最近结果：`30 passed`
- `conda run -n paperwiki python scripts/health_check_storage.py`
  - 已验证输出：
    - `SQLite OK: inserted and read test row`
    - `Chroma OK: inserted and queried test document`
    - `Storage health check passed`

## Remaining Work

- 已完成阶段：1-4。
- 剩余阶段：5-16，共 12 个阶段。

## Next Stage Adjustment

- 下一阶段：阶段 5，结构化知识 JSON。
- 调整后的目标：消费阶段 2、3、4 的结果，定义并校验稳定的 `paper_knowledge.json`，但不写 SQLite 或 Chroma。
- 调整后的验收要求：
  - 能序列化和读取合法 `paper_knowledge.json`。
  - 缺少必填 metadata、classification、summary 或 note_path 时给出明确错误。
  - 高层语义总结必须带 confidence、source_type、memory_status、task_type 和 evidence_refs。
  - 缺少证据且属于 LLM 推断的语义记忆必须进入 draft，不能伪装为 active。
  - 能把阶段 4 的图片记录转换为 JSON image 记录。

