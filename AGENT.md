# AGENT 开发注意事项

本文件用于约束本项目后续开发流程。所有开发 Agent 和协作者在修改代码、文档、配置或数据结构前，都需要遵守这里的规则。

## 1. Git 分支与发布规则

- 项目使用 Git 进行版本管理。
- 远程 GitHub 仓库地址为：`https://github.com/liulv3/paper_wiki.git`。
- 在新的开发阶段开始之前，必须先从主分支创建新的阶段开发分支。
- 阶段开发分支命名建议使用清晰语义，例如：
  - `stage-01-init`
  - `stage-02-pdf-loader`
  - `stage-03-paper-summary`
  - `stage-04-image-extraction`
  - `stage-05-knowledge-json`
- 每个阶段只有在达到 `implementation_plan.md` 中对应阶段的验收标准后，才能合并回主分支。
- 合并回主分支后，必须将主分支推送到线上 GitHub 仓库。
- 不允许把未通过验收的阶段性代码直接并入主分支。

## 2. 阶段 Agent 协作与交接规则

- 每个阶段的 Producer Agent 在运行时必须记录自己完成的工作，包括：
  - 修改或新增的文件。
  - 实现的核心能力。
  - 运行过的验证命令及结果。
  - 未解决的问题、环境阻塞或需要主 Agent 决策的风险。
- 每个阶段的 Reviewer Agent 必须基于该阶段验收标准检查 Producer 的结果，并明确给出：
  - `APPROVED`
  - `APPROVED_WITH_ENVIRONMENT_BLOCKERS`
  - `CHANGES_REQUESTED`
- 只有 Reviewer 确认阶段达到验收要求后，主 Agent 才能把该阶段视为完成。
- 每个阶段结束后，主 Agent 必须先总结当前阶段完成情况，再根据当前代码状态、已发现问题和 `implementation_plan.md` 调整下一阶段的目标、任务边界和验收要求。
- 只有在主 Agent 确认下一阶段目标和验收要求没有问题后，才能创建下一阶段任务并分配给 Producer Agent。
- 不允许在未完成阶段总结、未调整下一阶段目标或未确认下一阶段验收要求的情况下，直接进入下一阶段开发。
- 每个阶段结束后，主 Agent 必须向用户输出简要阶段报告，说明：
  - 当前开发进展到哪个阶段。
  - 本阶段实现了哪些功能。
  - 已通过哪些验证。
  - 目前还剩哪些阶段未完成。
  - 下一步要做什么。
- 项目 16 个阶段必须按照 `docs/development_roadmap.md` 中的大阶段划分进行汇报。每个大阶段结束时，主 Agent 必须说明该大阶段可演示的功能，并用这些功能向用户证明该大阶段已经完成。
- 每个阶段必须生成 Agent 工作文档：
  - Producer 工作文档：`docs/agent_work/stage-XX-producer.md`
  - Reviewer 工作文档：`docs/agent_work/stage-XX-reviewer.md`
  - 主 Agent 阶段报告：`docs/stage_reports/stage-XX-report.md`
- Reviewer 必须用格式化输出向 Producer 反馈问题。每条问题必须包含：
  - 代码错误在哪里。
  - 明确指出失败点。
  - 解释为什么失败。
  - 给出修复方向。
- Producer 修复完成后必须通知 Reviewer 复验。Reviewer 继续检查，直到验收成功或达到最大重试次数。
- 同一阶段 Producer/Reviewer 修复闭环最多允许 5 次。超过 5 次仍不能通过验收时，主 Agent 必须中断该阶段流程，向用户汇报阻塞原因、已尝试修复、剩余风险和建议方案，不得继续进入下一阶段。
- Reviewer 验收完成后，主 Agent 必须查看 Producer 和 Reviewer 的工作文档，再基于当前阶段累计完成情况向用户汇报项目进度。

## 3. 问题排查与修改原则

- 当代码出现问题时，必须先定位问题来源，再修改代码。
- 不允许在没有定位清楚问题的情况下重写整个文件、整个模块或整套流程。
- 修复问题时应优先做最小范围修改：
  - 如果是函数内部逻辑错误，只修改对应函数。
  - 如果是配置读取错误，只修改配置相关代码。
  - 如果是数据库 schema 或查询错误，只修改对应 schema、迁移或查询语句。
  - 如果是 Prompt 输出结构错误，优先修改对应 Prompt 或解析逻辑。
- 如果确实需要大范围重构，必须先说明原因、影响范围、替代方案和验收方式。
- 修改完成后，需要运行与问题直接相关的验证命令，确认问题已经解决。
