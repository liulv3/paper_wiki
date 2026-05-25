# Agent 工作文档规范

每个阶段必须生成两个 Agent 工作文档：

- `stage-XX-producer.md`
- `stage-XX-reviewer.md`

## Producer 文档模板

```markdown
# Stage XX Producer Work

## Scope

- 本阶段目标：
- 本阶段不做：

## Changes

- 新增文件：
- 修改文件：
- 关键实现：

## Verification

- 命令：
- 结果：

## Handoff Notes

- 风险：
- 环境阻塞：
- 需要 Reviewer 重点检查：
```

## Reviewer 文档模板

```markdown
# Stage XX Reviewer Work

## Review Decision

APPROVED | APPROVED_WITH_ENVIRONMENT_BLOCKERS | CHANGES_REQUESTED

## Findings

### Finding 1

- 代码错误在哪里：
- 明确失败点：
- 为什么失败：
- 修复方向：

## Verification

- 命令：
- 结果：

## Final Acceptance

- 是否满足阶段验收：
- 剩余风险：
```

## 修复闭环规则

- Reviewer 输出 `CHANGES_REQUESTED` 后，Producer 必须按 Finding 逐条修复。
- Producer 修复后更新 Producer 工作文档，并通知 Reviewer 复验。
- 每个阶段最多 5 次修复闭环。
- 超过 5 次仍未通过时，主 Agent 必须中断该阶段并向用户汇报。

