# 论文阅读与研究记忆 Agent 实现计划

> 项目根目录：`D:\yanjiusheng\博士申请与机器人简历\EmbbedingAI\Project`
>
> 后续本项目的代码、文档、数据样例、配置模板和实验记录都统一在该文件夹下发展。除非后续明确调整目录，否则不在其他位置分散创建项目文件。

## 1. 项目目标

实现一个基于 LangChain 的 AI 智能体应用，用于辅助学生阅读论文、总结论文、对比论文、保存阅读记忆，并基于历史阅读内容生成研究想法。

项目的核心方向不只是“生成一篇 Markdown 笔记”，而是建立一套论文知识处理流水线：完整分析论文、提取关键图片、生成结构化知识 JSON、写入结构化数据库和向量数据库，最终支持快速回答“找出曾经看过的 3 篇关于视频生成的 LLM 论文”这类历史检索请求。

借鉴 DigimonGPT 的分层记忆思想，本项目的记忆机制需要从“论文内容存储”升级为“证据记忆 + 语义记忆 + 程序性记忆”的组合：既保存论文中可回溯的原始证据，也保存经过校验的高层语义知识，还保存成功任务的处理流程，并通过质量门控、动态记忆回放和长期维护机制降低记忆污染。

应用需要支持：

- 上传或指定 PDF 论文文件。
- 自动解析论文文本。
- 输出结构化论文总结。
- 调用 `paper-analyze` 流程生成完整论文分析笔记。
- 调用 `extract-paper-images` 流程提取架构图、方法图、实验结果图等关键图片。
- 为每篇论文生成 `paper_knowledge.json`，作为数据库写入的稳定结构化来源。
- 保存论文摘要、关键词、方法、贡献点和用户历史问答。
- 为每条高层语义记忆绑定原文证据、图片证据、置信度、来源类型和记忆状态。
- 支持把成功的论文检索、论文对比和选题生成流程沉淀为程序性记忆。
- 支持根据问题复杂度动态决定回放多少条语义记忆、证据记忆和程序性记忆。
- 支持长期记忆维护，包括低置信度记忆降权、冲突记忆标记、重复记忆合并和低价值记忆清理。
- 基于 SQLite 保存结构化论文元数据，基于 Chroma 做长期语义记忆检索。
- 使用 DeepSeek v4 作为主力大模型，API Key 由用户后续在官网配置。
- 支持跨论文问答、论文对比和研究选题生成。
- 支持基于历史阅读记录的精确过滤 + 语义排序，例如按领域、主题、方法、数据集、阅读状态、评分和时间检索论文。

## 2. 技术选型

### 2.1 Agent 框架

使用 LangChain。

原因：

- 工具调用、Prompt 管理、Retriever、Memory 和 Chain 生态成熟。
- 适合快速构建 PDF 阅读、RAG、Agent 工具编排应用。
- 后续可以平滑升级到 LangGraph，实现更稳定的多步骤 Agent 工作流。

### 2.2 记忆存储

使用 SQLite + Chroma 的双存储设计。

原因：

- SQLite 负责结构化过滤，保存论文元数据、主题标签、方法、数据集、图片索引、阅读状态和评分。
- Chroma 负责语义检索，保存摘要、章节片段、方法说明、洞察、历史问答等向量化内容。
- 两者结合可以同时支持精确查询和模糊语义匹配，避免只靠向量库导致过滤不稳定。

典型查询流程：

```text
用户问题：找出曾经看过的 3 篇关于视频生成的 LLM 论文
        |
        v
解析查询意图：limit=3, read_status=read/analyzed, topics=video generation + LLM
        |
        v
SQLite 精确过滤候选论文
        |
        v
Chroma 按用户原问题做语义重排
        |
        v
返回标题、相关原因、笔记路径、关键图片路径
```

### 2.3 大模型

使用 DeepSeek v4。

计划通过环境变量配置：

```bash
DEEPSEEK_API_KEY=你的 API Key
DEEPSEEK_BASE_URL=DeepSeek 官方 API 地址
DEEPSEEK_MODEL=deepseek-v4
```

实际模型名和 API 地址以 DeepSeek 官网配置为准。

### 2.4 PDF 解析

优先使用 PyMuPDF。

原因：

- 本地解析稳定。
- 对英文论文 PDF 支持较好。
- 便于提取全文、页码和章节文本。

### 2.5 前端界面

建议使用 Streamlit。

原因：

- 开发成本低。
- 适合展示 PDF 上传、论文总结、历史记忆检索和对比结果。
- 课程汇报时容易演示。

### 2.6 论文分析与图片提取技能

复用当前项目中的两个 Markdown Skill 作为设计来源：

- `Project/paper-analyze/SKILL.md`：负责单篇论文深度分析，生成详细笔记、价值评估、相关论文对比、技术路线定位和知识图谱更新信息。
- `Project/extract-paper-images/SKILL.md`：负责从 arXiv 源码包和 PDF 中提取论文关键图片，生成 `images/index.md`，并返回可在笔记中引用的图片路径。

实际实现时不直接依赖 Skill 运行环境，而是把其中的流程固化为项目模块：

- `src/paper_analyzer.py`
- `src/image_extractor.py`
- `src/knowledge_schema.py`
- `src/knowledge_writer.py`
- `src/paper_db.py`
- `src/search_agent.py`

## 3. 推荐目录结构

项目后续统一放在：

```text
D:\yanjiusheng\博士申请与机器人简历\EmbbedingAI\Project
```

建议目录结构：

```text
Project/
├── README.md
├── requirements.txt
├── .env.example
├── app.py
├── data/
│   ├── papers/
│   ├── chroma/
│   └── paper_memory.sqlite3
├── docs/
│   ├── implementation_plan.md
│   ├── memory_system_survey.md
│   └── demo_script.md
├── src/
│   ├── config.py
│   ├── pdf_loader.py
│   ├── image_extractor.py
│   ├── text_splitter.py
│   ├── llm.py
│   ├── prompts.py
│   ├── knowledge_schema.py
│   ├── knowledge_writer.py
│   ├── paper_db.py
│   ├── memory_store.py
│   ├── paper_analyzer.py
│   ├── search_agent.py
│   ├── paper_agent.py
│   └── schemas.py
└── tests/
    ├── test_pdf_loader.py
    ├── test_image_extractor.py
    ├── test_knowledge_writer.py
    ├── test_paper_db.py
    ├── test_memory_store.py
    ├── test_search_agent.py
    └── test_paper_agent.py
```

## 4. 系统架构

整体架构如下：

```text
用户输入 PDF / arXiv ID / 问题
        |
        v
Streamlit 前端
        |
        v
LangChain Agent 调度层
        |
        +--> paper-analyze 论文深度分析流程
        |
        +--> extract-paper-images 关键图片提取流程
        |
        +--> PDF 解析工具
        |
        +--> 论文总结与知识抽取 Chain
        |
        +--> 记忆质量门控与证据绑定
        |
        +--> SQLite 结构化论文数据库
        |
        +--> Chroma 语义记忆检索工具
        |
        +--> Procedural Memory 程序性记忆检索
        |
        +--> dynamic replay 动态记忆回放策略
        |
        +--> 论文对比工具 / 研究选题生成工具
        |
        v
DeepSeek v4 生成回答、总结和结构化知识
        |
        v
Markdown 笔记 + paper_knowledge.json + SQLite 写入 + Chroma 写入
```

完整论文分析的数据流如下：

```text
论文 ID / PDF
        |
        v
获取元数据、PDF 文本和 arXiv 源码包
        |
        +--> 提取关键图片并生成 images/index.md
        |
        +--> 生成完整 Markdown 论文笔记
        |
        +--> 生成 paper_knowledge.json
        |
        v
记忆质量门控：校验必填字段、证据链、置信度和记忆状态
        |
        v
写入 SQLite：标题、作者、领域、主题、方法、数据集、评分、图片路径、证据链、阅读状态
        |
        v
写入 Chroma：Episodic Memory、Semantic Memory、历史问答和可检索洞察
        |
        v
写入 Procedural Memory：历史检索、论文对比和选题生成等成功任务流程
```

## 5. 智能体能力设计

### 5.1 论文总结能力

输入：PDF 文件或 PDF 路径。

输出：

- 论文标题
- 研究背景
- 解决的问题
- 核心方法
- 实验设计
- 实验结果
- 局限性
- 未来工作
- 适合学生继续研究的方向

### 5.2 完整论文分析能力

输入：arXiv ID、PDF 路径或论文标题。

处理流程：

1. 识别论文来源，获取标题、作者、摘要、发布日期、链接等元数据。
2. 下载或读取 PDF，优先从 arXiv 源码包获取 TeX 和图片资源。
3. 调用图片提取流程，生成论文图片目录和 `images/index.md`。
4. 调用 DeepSeek v4 生成完整论文分析笔记。
5. 输出结构化知识 JSON，供数据库写入使用。

输出：

- Markdown 论文笔记。
- 图片目录和图片索引。
- `paper_knowledge.json`。
- SQLite 论文记录。
- Chroma 语义记忆记录。

### 5.3 论文问答能力

输入：用户针对当前论文的问题。

处理流程：

1. 从当前论文文本中检索相关片段。
2. 从 Chroma 历史记忆中检索相关论文总结和历史问答。
3. 将检索结果和用户问题一起发送给 DeepSeek v4。
4. 输出带依据的回答。

### 5.4 跨论文对比能力

输入：两个或多个论文标题、文件名或主题关键词。

输出：

- 研究背景对比
- 问题定义对比
- 方法路线对比
- 数据集和实验对比
- 优缺点对比
- 可融合的研究机会

### 5.5 研究选题生成能力

输入：用户研究兴趣或历史阅读记录。

输出：

- 3 到 5 个研究选题
- 每个选题的研究动机
- 可能方法
- 可用数据
- 技术难点
- 预期创新点

### 5.6 历史论文快速检索能力

输入：用户自然语言检索请求。

示例：

- 找出曾经看过的 3 篇关于视频生成的 LLM 论文。
- 哪些论文用了 MSR-VTT 数据集？
- 找出评分最高的多模态 Agent 论文。
- 展示某篇论文的架构图和主要贡献。

处理流程：

1. 将用户请求解析为结构化查询条件，例如 `limit`、`topic`、`method`、`dataset`、`read_status`、`sort`。
2. 使用 SQLite 做精确过滤，筛选候选论文。
3. 使用 Chroma 对候选论文进行语义重排。
4. 返回论文标题、相关原因、评分、阅读时间、笔记路径和关键图片路径。

## 6. 记忆系统设计

本项目不只保存聊天记录，而是设计成一个简化版智能体长期记忆系统。借鉴 DigimonGPT 的层次化记忆设计，本项目把记忆拆成工作记忆、Episodic Memory、Semantic Memory、Procedural Memory、情节记忆和结构化论文知识库。核心原则是：原始证据和高层结论分开存储，成功流程和论文知识分开存储，检索时按问题复杂度动态回放。

### 6.1 工作记忆

内容：当前会话中用户上传的论文、当前问题、最近几轮对话、当前正在分析的论文 ID、当前检索候选集。

实现方式：

- Streamlit session state。
- LangChain prompt context。
- 临时内存对象，不默认写入长期数据库。

用途：

- 保持当前任务连续性。
- 支持用户继续追问当前论文。
- 避免把一次会话中的临时上下文误写成长久记忆。

### 6.2 Episodic Memory：论文原始证据库

Episodic Memory 保存“论文中实际出现过什么”，对应 DigimonGPT 中可回溯的底层证据。它不负责总结观点，而负责保留可引用、可验证、可定位的论文证据。

内容：

- PDF 文本 chunk。
- 页码、章节、段落位置。
- 表格内容和实验结果片段。
- 图片路径、caption、图片类型。
- 关键公式和定义。
- 与某条语义记忆关联的原文证据。

实现方式：

- SQLite 保存结构化证据索引。
- Chroma 保存可语义检索的 chunk、caption 和实验片段。
- 每条证据带 `paper_id`、`section`、`page`、`chunk_id` 或 `image_path`。

用途：

- 支撑“这个结论来自哪里”的回答。
- 为 Semantic Memory 提供证据链。
- 在发现语义记忆冲突时回溯原文。

### 6.3 Semantic Memory：经过校验的高层论文知识

Semantic Memory 保存“系统已经理解出的论文知识”，包括贡献、方法、局限、结论、未来工作和研究机会。它不能直接等同于 LLM 生成文本，必须尽量绑定证据和置信度。

内容：

- 论文摘要、关键词、方法、贡献点、未来工作。
- 经过校验的高层结论。
- 可用于跨论文对比的标准化维度。
- 可用于研究选题生成的洞察。

实现方式：

- 使用 embedding 写入 Chroma。
- 每篇论文按总结条目、章节主题或知识类型分块存储。
- 每条语义记忆绑定 `evidence_refs`、`confidence`、`source_type`、`memory_status`。

用途：

- 根据语义相似度检索历史论文。
- 支持跨论文问答、论文对比和研究选题生成。
- 减少重复解析同一论文的成本。

推荐 Chroma collection：

```text
paper_summaries
paper_chunks
paper_qa
paper_insights
paper_evidence
procedural_memories
```

每条 Chroma 记录必须带 metadata：

```json
{
  "paper_id": "arXiv:XXXX.XXXXX",
  "title": "论文标题",
  "domain": "视频生成",
  "topics": "LLM, text-to-video, multimodal generation",
  "memory_type": "episodic | semantic | procedural | qa | insight",
  "section": "abstract | method | experiment | contribution | limitation | future_work",
  "quality_score": 8.2,
  "confidence": 0.82,
  "status": "draft | active | rejected | outdated | conflict",
  "source_type": "paper_text | paper_image | llm_extracted_with_evidence | user_note | qa_history",
  "task_type": "paper_summary | paper_search | paper_compare | research_ideation",
  "last_used_at": "最近使用时间",
  "note_path": "papers/视频生成/论文标题.md",
  "created_at": "创建时间"
}
```

### 6.4 Procedural Memory：任务流程经验库

Procedural Memory 保存“怎么完成某类任务”，不是保存论文内容。它借鉴 DigimonGPT 中“成功 workflow 抽象成一般化操作指南”的思想，用来降低 Agent 每次临场选择工具的不稳定性。

内容：

- 历史论文检索流程。
- 跨论文对比流程。
- 研究选题生成流程。
- 单篇论文完整分析流程。
- 任务触发样例、默认参数、必要过滤条件和工具调用顺序。

示例：

```json
{
  "task_type": "find_read_papers_by_topic",
  "trigger_examples": [
    "找出曾经看过的3篇关于视频生成的LLM论文",
    "我之前读过哪些多模态Agent论文"
  ],
  "workflow": [
    "parse_query_filters",
    "query_sqlite_by_read_status_and_topics",
    "rerank_candidates_with_chroma",
    "return_top_k_with_reasons_and_note_paths"
  ],
  "required_filters": ["read_status", "topics"],
  "default_limit": 3,
  "confidence": 0.85,
  "status": "active"
}
```

实现方式：

- 初期用固定 prompt template 和 JSON 配置。
- 后续把成功任务流程写入 SQLite `procedural_memories` 表。
- 对高频成功流程写入 Chroma，便于根据用户请求语义检索相关流程。

用途：

- 稳定历史论文检索、论文对比和选题生成。
- 让 Agent 先选流程，再选工具。
- 支持逐步沉淀“项目自己的使用经验”。

### 6.5 情节记忆

内容：用户读过哪些论文、什么时候读、问过哪些问题、系统给过哪些回答、哪些检索结果被用户采纳。

实现方式：

- SQLite 保存结构化阅读日志。
- Chroma 保存与问答内容相关的语义片段。
- `last_used_at` 和 `usefulness_score` 记录记忆近期价值。

用途：

- 回答“我之前读过哪些论文”。
- 生成个人阅读轨迹。
- 支持个性化研究建议。
- 为记忆维护和遗忘策略提供依据。

### 6.6 结构化论文知识库

内容：论文元数据、领域、主题、方法、任务、数据集、模型、指标、评分、图片路径、笔记路径、阅读状态、证据链和记忆质量状态。

实现方式：

- 使用 SQLite 作为主结构化数据库。
- 使用 `paper_knowledge.json` 作为每篇论文入库前的标准中间格式。
- 所有数据库写入都从 `paper_knowledge.json` 读取，避免从 Markdown 文本中反向解析。

建议 SQLite 表：

```sql
papers(
  id TEXT PRIMARY KEY,
  title TEXT,
  authors TEXT,
  abstract TEXT,
  domain TEXT,
  venue TEXT,
  publish_date TEXT,
  note_path TEXT,
  image_index_path TEXT,
  quality_score REAL,
  read_status TEXT,
  created_at TEXT,
  updated_at TEXT
);

paper_tags(paper_id TEXT, tag TEXT);
paper_topics(paper_id TEXT, topic TEXT);
paper_methods(paper_id TEXT, method TEXT);
paper_datasets(paper_id TEXT, dataset TEXT);

paper_memories(
  id TEXT PRIMARY KEY,
  paper_id TEXT,
  memory_type TEXT,
  section TEXT,
  content TEXT,
  confidence REAL,
  source_type TEXT,
  status TEXT,
  task_type TEXT,
  last_used_at TEXT,
  usefulness_score REAL,
  created_at TEXT
);

memory_evidence(
  id TEXT PRIMARY KEY,
  memory_id TEXT,
  paper_id TEXT,
  evidence_type TEXT,
  section TEXT,
  page INTEGER,
  chunk_id TEXT,
  image_path TEXT,
  caption TEXT,
  quote TEXT,
  created_at TEXT
);

procedural_memories(
  id TEXT PRIMARY KEY,
  task_type TEXT,
  trigger_examples TEXT,
  workflow_json TEXT,
  required_filters TEXT,
  default_limit INTEGER,
  confidence REAL,
  status TEXT,
  last_used_at TEXT,
  usefulness_score REAL,
  created_at TEXT,
  updated_at TEXT
);

memory_conflicts(
  id TEXT PRIMARY KEY,
  memory_id_a TEXT,
  memory_id_b TEXT,
  conflict_type TEXT,
  description TEXT,
  status TEXT,
  created_at TEXT,
  resolved_at TEXT
);

paper_images(
  id TEXT PRIMARY KEY,
  paper_id TEXT,
  path TEXT,
  source TEXT,
  image_type TEXT,
  caption TEXT
);
```

### 6.7 记忆质量门控

长期记忆不能把所有 LLM 输出直接写入。写入前必须做轻量质量门控。

门控规则：

- 必填字段完整：`paper_id`、`title`、`domain`、`topics`、`summary`、`note_path`。
- Semantic Memory 必须尽量绑定至少一条 `evidence_refs`。
- LLM 推断类记忆需要设置 `confidence`。
- 低置信度记忆先写入 `draft`，默认不参与检索。
- 与已有 active 记忆冲突时写入 `memory_conflicts`，并将新记忆标为 `conflict` 或 `draft`。

推荐记忆状态：

```text
draft | active | rejected | outdated | conflict
```

### 6.8 动态记忆回放

固定 top-k 容易带来两个问题：简单问题塞入太多记忆会产生噪声，复杂问题回放太少又不够支撑推理。因此默认检索策略使用 dynamic replay。

复杂度判断因素：

- 用户问题是否包含对比、归纳、选题、跨论文分析。
- 查询关键词数量和主题跨度。
- 是否需要同时访问 SQLite、Chroma 和 Procedural Memory。
- LLM 对问题复杂度的 0 到 1 评分。

推荐回放范围：

```text
semantic_k: 1-5
episodic_k: 0-5
procedural_k: 1-3
```

示例：

- 简单查询：“找出 3 篇视频生成 LLM 论文” -> 少量 Semantic Memory + SQLite 过滤结果。
- 复杂查询：“对比我读过的视频生成 LLM 论文，找出博士申请方向的研究空白” -> 更多 Semantic Memory + Procedural Memory + 相关证据片段。

### 6.9 长期记忆维护

长期运行后需要处理重复、过期、低价值和冲突记忆。

维护字段：

- `last_used_at`：最近一次被检索使用时间。
- `usefulness_score`：用户采纳、点击或引用后提高分数。
- `duplicate_of`：后续可加入，用于重复记忆合并。
- `confidence`：低置信度记忆检索时降权。
- `status`：控制记忆是否参与默认检索。

维护策略：

- active 记忆默认参与检索。
- draft、conflict、rejected 记忆默认不参与普通检索。
- 长期未使用且低分记忆可进入清理候选。
- 冲突记忆需要回溯 `memory_evidence` 后再决定保留哪一条。

## 7. 开发阶段计划

### 阶段 1：项目初始化

目标：建立基础工程结构，并确认 SQLite 与 Chroma 能在本地正常初始化、写入和读取。

任务：

- 创建项目目录结构。
- 创建 `requirements.txt`。
- 创建 `.env.example`。
- 创建 `README.md`。
- 创建 `AGENT.md`，记录项目开发注意事项、分支管理规则、问题排查原则和协作约束。
- 初始化 Git 仓库，并配置远程 GitHub 仓库：`https://github.com/liulv3/paper_wiki.git`。
- 建立主分支和阶段开发分支规则：每个新的开发阶段开始前必须从主分支创建新分支。
- 确认 DeepSeek API 配置方式。
- 在 `requirements.txt` 中加入 Chroma 相关依赖，例如 `chromadb` 和 LangChain 对应集成包。
- 确认 SQLite 使用 Python 标准库 `sqlite3`，不需要额外服务安装。
- 创建本地数据目录：`data/`、`data/chroma/`、`data/papers/`。
- 创建 SQLite 初始化脚本或初始化函数，用于生成 `data/paper_memory.sqlite3`。
- 创建最小 Chroma 初始化脚本或初始化函数，用于在 `data/chroma/` 下创建持久化 collection。
- 写一个最小健康检查脚本，例如 `scripts/health_check_storage.py`，同时验证 SQLite 和 Chroma 的写入、读取和清理。

验收标准：

- 能安装依赖。
- 能读取 `.env` 配置。
- 能启动一个空的 Streamlit 页面。
- 能通过 `git status` 确认项目处于 Git 管理下。
- 能通过 `git remote -v` 确认远程仓库指向 `https://github.com/liulv3/paper_wiki.git`。
- 能在阶段开发分支完成验收后合并回主分支，并推送到 GitHub。
- 运行 SQLite 健康检查后，能创建 `data/paper_memory.sqlite3`，创建测试表，插入一条测试论文记录，并成功读取。
- 运行 Chroma 健康检查后，能在 `data/chroma/` 下创建测试 collection，写入一条测试文本和 metadata，并能通过查询取回。
- 健康检查脚本结束后输出明确结果，例如：

```text
SQLite OK: inserted and read test row
Chroma OK: inserted and queried test document
Storage health check passed
```

- 如果 SQLite 或 Chroma 初始化失败，脚本应输出明确错误原因，例如目录不存在、依赖未安装、collection 创建失败或查询结果为空。

### 阶段 2：PDF 解析模块

目标：能读取论文 PDF 并提取文本。

任务：

- 实现 `src/pdf_loader.py`。
- 使用 PyMuPDF 提取每页文本。
- 保留页码信息。
- 对空页、扫描版 PDF 做错误提示。

验收标准：

- 输入 PDF 路径后返回论文全文。
- 每段文本带页码 metadata。

### 阶段 3：文本切分和论文总结

目标：能对单篇论文生成结构化总结。

任务：

- 实现 `src/text_splitter.py`。
- 实现 `src/prompts.py`。
- 实现 `src/llm.py`，封装 DeepSeek v4 调用。
- 实现论文总结 Chain。

验收标准：

- 输入一篇论文，输出固定结构的中文总结。
- 输出包含研究背景、问题、方法和未来工作。

### 阶段 4：论文图片提取模块

目标：复用 `extract-paper-images/SKILL.md` 的设计，提取论文关键图片并生成图片索引。

任务：

- 实现 `src/image_extractor.py`。
- 支持 arXiv ID 和本地 PDF 路径。
- 优先从 arXiv 源码包提取图片。
- 回退到 PDF 直接提取和 TikZ/PGFplots 裁剪策略。
- 生成 `papers/[领域]/[论文标题]/images/index.md`。
- 为每张图片记录来源、路径、类型和 caption。

验收标准：

- 能为一篇 arXiv 论文生成图片目录。
- 能输出架构图、方法图、实验结果图等候选关键图片。
- 能把图片信息写入 `paper_knowledge.json`。

### 阶段 5：结构化知识 JSON

目标：每次完整论文分析时生成稳定的结构化知识文件。

任务：

- 实现 `src/knowledge_schema.py`。
- 定义 `paper_knowledge.json` 的字段规范。
- 从论文分析结果中抽取 metadata、classification、summary、entities、evaluation、images、relations。
- 从论文原文、图片和表格中抽取 `evidence_refs`，为高层语义记忆绑定证据。
- 为语义记忆生成 `confidence`、`source_type`、`memory_status` 和 `task_type`。
- 校验必填字段：paper_id、title、domain、topics、summary、note_path、created_at、memory_status。

验收标准：

- 每篇分析过的论文都有一个 `paper_knowledge.json`。
- JSON 能直接用于 SQLite 和 Chroma 写入。
- JSON 中的高层语义结论能追踪到 PDF chunk、页码、章节或图片证据。
- 字段缺失时能给出明确错误提示。

推荐 JSON 结构：

```json
{
  "metadata": {
    "paper_id": "arXiv:XXXX.XXXXX",
    "title": "论文标题",
    "authors": ["作者"],
    "publish_date": "YYYY-MM-DD",
    "links": {
      "arxiv": "https://arxiv.org/abs/XXXX.XXXXX",
      "pdf": "https://arxiv.org/pdf/XXXX.XXXXX"
    }
  },
  "classification": {
    "domain": "视频生成",
    "topics": ["LLM", "text-to-video", "multimodal generation"],
    "task_types": ["text-to-video generation"],
    "technical_route": "LLM-guided video generation"
  },
  "summary": {
    "background": {
      "content": "研究背景",
      "confidence": 0.82,
      "source_type": "llm_extracted_with_evidence",
      "memory_status": "active",
      "task_type": "paper_summary",
      "evidence_refs": [
        {
          "type": "text_chunk",
          "section": "introduction",
          "page": 1,
          "chunk_id": "chunk_001"
        }
      ]
    },
    "problem": {
      "content": "解决的问题",
      "confidence": 0.84,
      "source_type": "llm_extracted_with_evidence",
      "memory_status": "active",
      "task_type": "paper_summary",
      "evidence_refs": []
    },
    "method": {
      "content": "核心方法",
      "confidence": 0.86,
      "source_type": "llm_extracted_with_evidence",
      "memory_status": "active",
      "task_type": "paper_summary",
      "evidence_refs": [
        {
          "type": "image",
          "path": "images/framework.png",
          "caption": "overall framework"
        }
      ]
    },
    "results": {
      "content": "实验结果",
      "confidence": 0.8,
      "source_type": "llm_extracted_with_evidence",
      "memory_status": "active",
      "task_type": "paper_summary",
      "evidence_refs": []
    },
    "limitations": {
      "content": "局限性",
      "confidence": 0.72,
      "source_type": "llm_inferred",
      "memory_status": "draft",
      "task_type": "paper_summary",
      "evidence_refs": []
    },
    "future_work": {
      "content": "未来工作",
      "confidence": 0.75,
      "source_type": "llm_extracted_with_evidence",
      "memory_status": "active",
      "task_type": "research_ideation",
      "evidence_refs": []
    }
  },
  "entities": {
    "methods": [],
    "datasets": [],
    "models": [],
    "metrics": [],
    "baselines": []
  },
  "evaluation": {
    "innovation": 8,
    "technical_quality": 8,
    "experiment_sufficiency": 7,
    "writing_quality": 8,
    "practicality": 7,
    "overall": 7.8
  },
  "images": [],
  "relations": [],
  "procedural_candidates": [
    {
      "task_type": "paper_compare",
      "workflow": ["retrieve_related_papers", "extract_common_dimensions", "compare_methods", "summarize_research_gap"],
      "confidence": 0.7,
      "memory_status": "draft"
    }
  ]
}
```

### 阶段 6：SQLite 结构化论文数据库

目标：支持精确过滤和历史阅读记录查询。

任务：

- 实现 `src/paper_db.py`。
- 创建 `data/paper_memory.sqlite3`。
- 建表：papers、paper_tags、paper_topics、paper_methods、paper_datasets、paper_memories、memory_evidence、procedural_memories、memory_conflicts、paper_images。
- 实现 upsert 逻辑，避免重复写入同一论文。
- 支持按 read_status、topic、method、dataset、domain、quality_score、created_at 查询。
- 支持按 confidence、status、source_type、task_type 查询和过滤记忆。
- 支持从 memory_evidence 回溯某条语义记忆的 PDF 页码、chunk 或图片证据。

验收标准：

- 论文分析完成后，结构化信息能写入 SQLite。
- 能查询“已分析/已阅读”的论文。
- 能按主题和方法过滤论文。
- 能查询 active 记忆并默认排除 draft、rejected、conflict 记忆。
- 能查看某条记忆对应的证据链。

### 阶段 7：Chroma 记忆库

目标：保存和检索论文记忆。

任务：

- 实现 `src/memory_store.py`。
- 配置 Chroma 持久化目录 `data/chroma/`。
- 保存论文总结、章节片段和历史问答。
- 保存 Episodic Memory、Semantic Memory、Procedural Memory 的可检索文本。
- 支持按用户问题检索相关记忆。
- 支持按 status、confidence、source_type、task_type 做 metadata 过滤。

验收标准：

- 总结过的论文能写入 Chroma。
- 用户提问时能检索到相关历史论文内容。
- 低置信度或 draft 状态记忆不会默认进入普通问答上下文。

### 阶段 8：知识写入器

目标：把 `paper_knowledge.json` 同步写入 SQLite 和 Chroma。

任务：

- 实现 `src/knowledge_writer.py`。
- 从 `paper_knowledge.json` 读取结构化知识。
- 写入 SQLite 的元数据、标签、主题、方法、数据集、图片信息。
- 将摘要、方法、实验、贡献、局限、未来工作等文本写入 Chroma。
- 将 `evidence_refs` 写入 SQLite `memory_evidence` 表。
- 将可复用任务流程写入 SQLite `procedural_memories` 表。
- 对缺少证据或低置信度的语义记忆写入 `draft` 状态。
- 写入成功后更新论文 `read_status` 为 `analyzed`。

验收标准：

- 一次完整分析可以同时生成 Markdown、JSON、SQLite 记录和 Chroma 记录。
- 重复分析同一论文时不会产生重复主记录。
- Chroma metadata 中包含 paper_id、title、domain、topics、memory_type、section、note_path、confidence、status、source_type、task_type、last_used_at。

### 阶段 9：记忆证据绑定与质量门控

目标：避免错误语义被直接固化到长期记忆中。

任务：

- 实现证据链写入规则：Semantic Memory 必须尽量绑定 text_chunk、page、section 或 image_path。
- 实现 memory_status 规则：`draft | active | rejected | outdated | conflict`。
- 实现 confidence 阈值策略：低于阈值的记忆写入 draft，不进入默认检索。
- 实现冲突检测入口：当新记忆与已有 active 记忆明显矛盾时，写入 `memory_conflicts`。

验收标准：

- 每条高层语义记忆都能查看其证据来源或明确标记为 LLM 推断。
- draft、rejected、conflict 状态记忆不会默认进入问答上下文。
- 记忆冲突能被记录，后续可人工或模型复核。

### 阶段 10：程序性记忆库

目标：让系统沉淀“如何完成任务”的经验，而不只是沉淀论文内容。

任务：

- 实现 `procedural_memories` 的写入和读取。
- 为历史论文检索、跨论文对比、研究选题生成定义初始 workflow。
- 在 Agent 编排前先检索相关 Procedural Memory。
- 对成功使用的流程更新 `last_used_at` 和 `usefulness_score`。

验收标准：

- 用户提出历史检索类请求时，系统能匹配到检索流程。
- 用户提出跨论文对比时，系统能匹配到对比流程。
- 程序性记忆能作为 Agent 选择工具和组织回答的上下文。

### 阶段 11：动态记忆回放策略

目标：按问题复杂度动态控制回放记忆数量，避免固定 top-k 噪声。

任务：

- 实现查询复杂度评估：根据问题类型、关键词数量、是否跨论文、是否要求归纳/对比/选题生成判断复杂度。
- 设置默认回放范围：semantic_k 1-5、episodic_k 0-5、procedural_k 1-3。
- 简单查询优先使用 SQLite 精确过滤和少量语义记忆。
- 复杂查询增加 Semantic Memory、Episodic Memory 和 Procedural Memory 的回放数量。

验收标准：

- “找出 3 篇视频生成 LLM 论文”只回放少量相关记忆。
- “对比我读过的视频生成 LLM 论文并找研究空白”会回放更多论文洞察、证据和任务流程。
- 检索结果不会无条件固定 top-k。

### 阶段 12：LangChain Agent 编排

目标：让 Agent 自动选择任务流程。

任务：

- 实现 `src/paper_agent.py`。
- 定义工具：PDF 读取、完整论文分析、图片提取、知识写入、结构化检索、语义检索、论文对比、选题生成。
- 在选择工具前检索 Procedural Memory，优先使用已沉淀的成功任务流程。
- 根据问题复杂度调用 dynamic replay 策略。
- 根据用户输入判断任务类型。

验收标准：

- 用户上传 PDF 或输入 arXiv ID 时，Agent 自动生成完整分析并存入知识库。
- 用户问历史问题时，Agent 从 Chroma 检索后回答。
- 用户问结构化历史检索问题时，Agent 先查 SQLite，再用 Chroma 重排。
- 用户问复杂跨论文问题时，Agent 能同时使用语义记忆、证据记忆和程序性记忆。
- 用户要求对比论文时，Agent 能调用对比流程。

### 阶段 13：历史论文快速检索

目标：支持自然语言查询历史阅读记录。

任务：

- 实现 `src/search_agent.py`。
- 将用户查询解析成结构化条件。
- 使用 SQLite 精确过滤候选论文。
- 使用 Chroma 对候选论文做语义重排。
- 使用 dynamic replay 控制需要回放的语义记忆和证据记忆数量。
- 返回 top-k 论文、相关原因、笔记路径、图片路径。

验收标准：

- 能回答“找出曾经看过的 3 篇关于视频生成的 LLM 论文”。
- 能回答“哪些论文用了某个数据集/方法/模型”。
- 返回结果包含可点击的笔记路径和关键图片路径。
- 返回结果能说明匹配依据，必要时给出证据片段或图片路径。

### 阶段 14：长期记忆维护机制

目标：控制长期运行后的记忆污染、重复和膨胀。

任务：

- 为记忆更新 `last_used_at` 和 `usefulness_score`。
- 支持按 status 和 confidence 降权或排除记忆。
- 支持重复记忆合并候选标记。
- 支持冲突记忆复核入口。

验收标准：

- 长期未使用且低价值记忆可以被识别为清理候选。
- 冲突记忆不会直接进入默认检索。
- 用户采纳或频繁使用的记忆能提高排序权重。

### 阶段 15：Streamlit Demo

目标：做一个可演示界面。

任务：

- 实现 `app.py`。
- 支持 PDF 上传。
- 支持 arXiv ID 输入。
- 支持完整论文分析按钮。
- 支持图片索引展示。
- 支持历史记忆检索。
- 支持结构化论文库检索。
- 支持展示某条语义记忆的证据链。
- 支持展示记忆状态、置信度和来源类型。
- 支持自由问答输入框。
- 展示检索到的相关记忆片段。

验收标准：

- 可以在浏览器里完成完整演示。
- 至少能演示两篇论文的完整分析、图片提取、入库、检索和对比。

### 阶段 16：调研报告和展示材料

目标：完成作业汇报材料。

任务：

- 编写 `docs/memory_system_survey.md`。
- 总结 LangChain Memory、MemGPT/Letta、Generative Agents、Zep、GraphRAG、DigimonGPT 等记忆系统。
- 编写 `docs/demo_script.md`。
- 准备系统架构图和演示流程。

验收标准：

- 有可提交的调研报告。
- 有清晰的 Demo 演示脚本。
- 能说明本项目的记忆系统属于哪种设计。

## 8. 关键实现细节

### 8.1 DeepSeek v4 封装

`src/llm.py` 建议统一封装模型调用，避免在业务代码中散落 API 配置。

后续实现时建议支持：

- 从 `.env` 读取 API Key。
- 从 `.env` 读取 base_url。
- 从 `.env` 读取 model name。
- 调用失败时输出明确错误信息。

### 8.2 Chroma metadata 设计

每条记忆建议包含：

```json
{
  "doc_id": "论文唯一 ID",
  "paper_title": "论文标题",
  "source_file": "PDF 文件路径",
  "memory_type": "episodic | semantic | procedural | qa | insight",
  "section": "abstract | method | experiment | future_work",
  "confidence": 0.82,
  "status": "draft | active | rejected | outdated | conflict",
  "source_type": "paper_text | paper_image | llm_extracted_with_evidence | user_note | qa_history",
  "task_type": "paper_summary | paper_search | paper_compare | research_ideation",
  "last_used_at": "最近使用时间",
  "created_at": "创建时间"
}
```

### 8.3 SQLite 与 Chroma 协同检索

结构化检索请求优先走 SQLite，语义相关性排序再走 Chroma。

示例：

```text
用户：找出曾经看过的 3 篇关于视频生成的 LLM 论文
```

解析为：

```json
{
  "intent": "search_read_papers",
  "limit": 3,
  "filters": {
    "read_status": ["read", "analyzed"],
    "topics": ["video generation", "LLM"]
  },
  "sort": "relevance_or_recent"
}
```

执行：

1. SQLite 查询 `read_status in ('read', 'analyzed')`。
2. SQLite 过滤 `paper_topics` 和 `paper_tags` 中包含视频生成、LLM、多模态等同义主题。
3. 如果候选超过 limit，使用 Chroma 根据原始查询做语义重排。
4. 返回前 3 篇论文，并附带相关原因、评分、笔记路径和关键图片。

### 8.4 Prompt 输出格式

论文总结建议固定为：

```text
1. 研究背景
2. 解决的问题
3. 核心方法
4. 实验与结果
5. 局限性
6. 未来工作
7. 对相关方向学生的启发
```

这样便于展示，也便于写入记忆库。

### 8.5 图片信息设计

每张图片建议记录：

```json
{
  "paper_id": "arXiv:XXXX.XXXXX",
  "path": "images/framework.png",
  "source": "arxiv-source | pdf-figure | pdf-extraction",
  "image_type": "architecture | method | experiment_result | ablation | dataset | other",
  "caption": "图片说明",
  "created_at": "创建时间"
}
```

图片信息同时写入：

- `images/index.md`，方便人工查看。
- `paper_knowledge.json`，方便入库。
- SQLite `paper_images` 表，方便后续检索和展示。

### 8.6 证据链设计

每条高层语义记忆都应该尽量绑定证据链，避免“LLM 说了就入库”。

证据类型：

```text
text_chunk | image | table | formula | qa_history | user_note
```

推荐结构：

```json
{
  "memory_id": "memory_001",
  "paper_id": "arXiv:XXXX.XXXXX",
  "claim": "该论文提出一种 LLM-guided video generation 方法",
  "evidence_refs": [
    {
      "type": "text_chunk",
      "section": "method",
      "page": 4,
      "chunk_id": "chunk_023"
    },
    {
      "type": "image",
      "path": "images/framework.png",
      "caption": "overall framework"
    }
  ],
  "confidence": 0.82,
  "source_type": "llm_extracted_with_evidence",
  "memory_status": "active"
}
```

实现要求：

- 从 PDF chunk、图片索引和表格提取结果中生成 evidence_refs。
- SQLite `memory_evidence` 表保存证据索引。
- Chroma 只保存可检索文本和 metadata，不作为证据链的唯一来源。

### 8.7 记忆质量门控

写入长期记忆前需要执行质量门控。

门控规则：

- 缺少 `paper_id`、`title`、`domain`、`topics`、`content` 的记忆不写入。
- 缺少证据链但属于 LLM 推断的记忆写入 `draft`。
- `confidence` 低于默认阈值的记忆写入 `draft`。
- 与已有 active 记忆冲突的内容写入 `memory_conflicts`。
- 默认检索只使用 `status=active` 的记忆。

推荐默认阈值：

```text
active_confidence_min = 0.7
draft_confidence_min = 0.4
```

### 8.8 动态记忆回放

检索时不固定 top-k，而是根据任务复杂度动态决定回放数量。

复杂度特征：

- 是否包含“对比”“总结”“归纳”“研究空白”“选题”等复杂意图。
- 是否跨多篇论文。
- 是否需要同时使用结构化过滤和语义检索。
- 查询关键词数量和主题跨度。

推荐规则：

```text
simple_query:
  semantic_k = 1
  episodic_k = 0
  procedural_k = 1

medium_query:
  semantic_k = 3
  episodic_k = 2
  procedural_k = 1

complex_query:
  semantic_k = 5
  episodic_k = 5
  procedural_k = 3
```

要求：

- 简单历史检索优先 SQLite，不额外塞入大量原文片段。
- 复杂跨论文任务必须回放 Procedural Memory，避免 Agent 临场乱选工具。
- 回答中只展示必要证据，避免输出过长。

### 8.9 程序性记忆设计

Procedural Memory 用于保存任务流程，而不是保存论文知识。

首批内置任务类型：

```text
paper_summary
full_paper_analysis
find_read_papers_by_topic
paper_compare
research_ideation
show_paper_evidence
```

每条程序性记忆需要包含：

- `task_type`
- `trigger_examples`
- `workflow`
- `required_filters`
- `default_limit`
- `confidence`
- `status`
- `last_used_at`
- `usefulness_score`

Agent 执行顺序：

1. 解析用户意图。
2. 检索匹配的 Procedural Memory。
3. 根据流程决定调用 SQLite、Chroma、图片索引或论文分析工具。
4. 任务成功后更新该流程的 `last_used_at` 和 `usefulness_score`。

### 8.10 长期记忆维护

长期维护目标是减少记忆污染、重复和向量库膨胀。

维护策略：

- 用户采纳、点击、引用的记忆提高 `usefulness_score`。
- 长期未使用且低分的记忆进入清理候选。
- `draft` 和 `conflict` 默认不参与普通检索。
- 重复论文和重复结论后续通过 `duplicate_of` 字段合并。
- 冲突记忆必须回溯 evidence 后再人工或模型复核。

## 9. 风险与应对

### 9.1 DeepSeek v4 API 配置不确定

应对：

- 先写 `.env.example`。
- 具体 API Key、base_url、model name 等用户从官网确认后填入。
- 代码中不要硬编码密钥。

### 9.2 PDF 解析质量不稳定

应对：

- 优先支持文本型 PDF。
- 对扫描版 PDF 输出明确提示。
- 后续可加 OCR。

### 9.3 Chroma 检索结果噪声

应对：

- 每条记忆写入清晰 metadata。
- 检索时按 memory_type 过滤。
- 对论文总结和原文片段分开建 collection。

### 9.4 Markdown 难以反向解析

应对：

- Markdown 只作为人工阅读笔记。
- 数据库写入必须来自 `paper_knowledge.json`。
- `paper_knowledge.json` 生成后先做字段校验，再入库。

### 9.5 结构化标签不稳定

应对：

- Prompt 中明确要求输出 domain、topics、methods、datasets、models、metrics。
- 对常见领域和任务建立轻量归一化映射，例如 `text-to-video`、`video generation`、`视频生成` 统一映射。
- 检索时支持同义词扩展。

### 9.6 图片提取质量不稳定

应对：

- 优先使用 arXiv 源码包图片。
- 回退到 PDF 图片对象提取。
- 对 TikZ/PGFplots 图使用 caption 定位和区域裁剪。
- 对过小 logo、图标和装饰图做过滤。

### 9.7 Agent 过度复杂

应对：

- 第一版不追求完全自主 Agent。
- 先实现稳定的工具链和明确任务路由。
- 再逐步加入更复杂的 Agent 决策。

### 9.8 记忆污染和错误语义固化

风险：LLM 可能把错误总结、错误标签或无证据推断写入 Semantic Memory，后续检索会反复放大错误。

应对：

- Semantic Memory 写入前执行质量门控。
- 低置信度或缺证据的记忆写入 `draft`。
- 默认检索只使用 `active` 记忆。
- 每条高层结论尽量绑定 `memory_evidence`。

### 9.9 冲突记忆

风险：新分析结果可能与旧记忆矛盾，例如同一论文方法类型、数据集或结论判断不一致。

应对：

- 建立 `memory_conflicts` 表记录冲突。
- 冲突记忆默认不进入普通检索。
- 通过 evidence_refs 回溯原文后再复核。

### 9.10 固定 top-k 记忆噪声

风险：固定 top-k 会导致简单问题上下文过载，复杂问题上下文不足。

应对：

- 使用 dynamic replay。
- 简单查询优先 SQLite 精确过滤。
- 复杂任务增加 Semantic Memory、Episodic Memory 和 Procedural Memory 回放数量。

### 9.11 向量库膨胀和重复记忆

风险：长期分析论文后，Chroma 中可能堆积大量重复、低价值或过期记忆。

应对：

- 记录 `last_used_at` 和 `usefulness_score`。
- 对长期未使用且低价值记忆做清理候选标记。
- 后续增加重复记忆合并和归档策略。

## 10. 推荐开发顺序

1. 初始化项目结构。
2. 实现 PDF 解析。
3. 实现 DeepSeek v4 调用封装。
4. 实现单篇论文总结。
5. 实现图片提取模块。
6. 实现完整论文分析流程。
7. 生成 `paper_knowledge.json`。
8. 实现 SQLite 结构化论文数据库。
9. 接入 Chroma 保存论文语义记忆。
10. 实现 `knowledge_writer.py`，把 JSON 同步写入 SQLite 和 Chroma。
11. 实现记忆证据绑定和质量门控。
12. 实现程序性记忆库。
13. 实现 dynamic replay 动态记忆回放。
14. 实现历史论文快速检索。
15. 实现论文问答、论文对比和研究选题生成。
16. 实现长期记忆维护字段和基础策略。
17. 做 Streamlit 页面。
18. 写智能体记忆系统调研报告。
19. 准备演示脚本和答辩材料。

## 11. 最小可行版本定义

最小可行版本必须完成：

- 能上传或指定一篇 PDF。
- 能输入 arXiv ID 或本地 PDF 路径。
- 能调用 DeepSeek v4 生成论文结构化总结或完整分析。
- 能提取论文关键图片并生成图片索引。
- 能生成 `paper_knowledge.json`。
- 能把论文元数据、主题、方法、数据集、图片路径写入 SQLite。
- 能把论文摘要、方法、实验、贡献、局限、未来工作写入 Chroma。
- 能为至少部分高层语义记忆写入 evidence_refs、confidence、source_type 和 memory_status。
- 能默认过滤 draft、rejected、conflict 状态记忆。
- 能为历史论文检索使用一条内置 Procedural Memory。
- 能回答“找出曾经看过的 3 篇关于视频生成的 LLM 论文”这类历史检索请求。
- 能在 Streamlit 页面演示。

如果时间不足，论文对比、研究选题生成、知识图谱和 PPT 生成可以作为增强功能。

## 12. 后续扩展方向

- 从 LangChain 升级到 LangGraph，增强多步骤 Agent 的可控性。
- 增加 MCP 工具，把 PDF 读取、记忆检索、论文总结封装成标准工具。
- 增加用户画像记忆，记录研究兴趣和阅读偏好。
- 增加 GraphRAG，把论文、方法、任务、数据集建成知识图谱。
- 增加自动生成 PPT 或汇报稿能力。
- 增加论文引用网络分析。
- 增加检索同义词表和领域标签归一化能力。
- 增加图片 caption 识别和关键图自动分类能力。
- 增加更完整的 memory_conflicts 复核界面。
- 增加重复记忆合并、记忆遗忘和归档机制。
- 将 Procedural Memory 从自然语言流程升级为 tool graph 或 policy sketch。
- 引入更精细的 query complexity 评分模型，优化 dynamic replay。

## 13. 当前决策记录

- Agent 框架：LangChain。
- 记忆存储：SQLite + Chroma。
- 大模型：DeepSeek v4。
- 完整论文分析：参考 `Project/paper-analyze/SKILL.md` 固化为项目模块。
- 论文图片提取：参考 `Project/extract-paper-images/SKILL.md` 固化为项目模块。
- Markdown 笔记用于人工阅读，`paper_knowledge.json` 用于数据库写入。
- SQLite 用于精确过滤，Chroma 用于语义检索和重排。
- 记忆机制采用 Episodic Memory、Semantic Memory、Procedural Memory 的分层设计。
- 高层语义记忆需要尽量绑定 evidence_refs、confidence、source_type 和 memory_status。
- 默认检索只使用 active 记忆，draft、rejected、conflict 记忆不进入普通问答上下文。
- 检索上下文使用 dynamic replay，避免固定 top-k 造成噪声或上下文不足。
- 版本管理：项目使用 Git 管理，远程 GitHub 仓库为 `https://github.com/liulv3/paper_wiki.git`。
- 分支策略：每个开发阶段开始前从主分支创建阶段分支，达到验收标准后再合并回主分支，并推送到 GitHub。
- 问题排查策略：发现代码问题后必须精准定位并修改问题区域，不允许因为局部问题而重写整个文件或整套模块。
- API 配置：用户后续从 DeepSeek 官网配置。
- 项目目录：`D:\yanjiusheng\博士申请与机器人简历\EmbbedingAI\Project`。
- 后续项目文件均在该目录下继续发展。
