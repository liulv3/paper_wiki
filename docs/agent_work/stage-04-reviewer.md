# Stage 04 Reviewer Work

## Review Decision

APPROVED

## Findings

### Finding 1

- 代码错误在哪里：早期 `_safe_tar_members()` 对 arXiv 源码包解压过滤不完整。
- 明确失败点：未充分阻止 Windows drive absolute 路径或解析后逃逸目标目录的 tar member。
- 为什么失败：arXiv 源码包属于远程输入，不安全解压存在路径穿越风险。
- 修复方向：对每个 member 计算目标路径，确保解析后仍位于 extraction destination 内；拒绝 symlink 和 hardlink；补回归测试。

## Verification

- `conda run -n paperwiki python -m pytest tests -q`

## Final Acceptance

- 阶段 4 满足验收：本地 PDF 可生成图片记录和索引，arXiv source 优先逻辑可通过 fake downloader 离线验证，路径安全问题已修复。

