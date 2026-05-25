# Stage 01 Producer Work

## Scope

- 本阶段目标：初始化项目结构、配置模板、健康检查和最小 Streamlit 页面。
- 本阶段不做：PDF 解析、论文总结、图片提取、数据库业务 schema。

## Changes

- 新增文件：`.env.example`、`.gitignore`、`requirements.txt`、`app.py`、`src/config.py`、`src/storage_health.py`、`scripts/health_check_storage.py`、阶段 1 测试和数据目录占位文件。
- 新增文档：`AGENT.md`、`implementation_plan.md`、`deepseek_v4.md`、两个 Skill 参考目录。
- 关键实现：读取 `.env` 配置、创建数据目录、SQLite/Chroma 健康检查。

## Verification

- `conda run -n paperwiki python -m pytest tests -q`
- `conda run -n paperwiki python scripts/health_check_storage.py`

## Handoff Notes

- Chroma 持久化在当前中文路径下可能触发底层 SQLite I/O 问题，健康检查保留 PersistentClient 优先并回退 EphemeralClient 验证集合写读。
- SQLite 默认路径已按用户要求改为当前项目目录下 `paper_memory.sqlite3`。

