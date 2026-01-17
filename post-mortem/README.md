# Post-Mortem Skill

软件开发质量复盘系统，用于创建、管理、搜索尸检报告，从历史事件中学习并避免重复犯错。

## 功能

- **创建报告** - 使用标准化模板创建结构化的尸检报告
- **搜索检索** - 按标签、组件、严重级别、根因类别等条件搜索
- **冲突检测** - 检测 ID 重复、标题相似、教训重叠等冲突
- **知识聚合** - 按类别/组件聚合教训，分析趋势和模式
- **代码审查集成** - 在 PR 审查前搜索相关历史事件

## 目录结构

```
post-mortem/
├── SKILL.md                          # 主技能文件
├── scripts/
│   ├── validate_postmortem.py        # 文档验证
│   ├── search_postmortems.py         # 搜索检索
│   ├── detect_conflicts.py           # 冲突检测
│   └── aggregate_lessons.py          # 知识聚合
├── references/
│   ├── format-spec.md                # 文档格式规范
│   ├── root-cause-taxonomy.md        # 根因分类法
│   └── code-review-guide.md          # 代码审查集成指南
├── assets/templates/
│   └── postmortem-template.md        # 报告模板
└── examples/
    └── PM-2024-0001.md               # 示例报告
```

## 依赖

- Python 3.10+
- PyYAML (`pip install pyyaml`)

或使用 uv 运行（无需预装依赖）：

```bash
uv run --with pyyaml python3 scripts/<script>.py
```

## 使用方法

### 验证报告

```bash
# 验证单个文件
uv run --with pyyaml python3 scripts/validate_postmortem.py report.md

# 验证目录下所有报告
uv run --with pyyaml python3 scripts/validate_postmortem.py postmortems/

# 生成下一个可用 ID
uv run --with pyyaml python3 scripts/validate_postmortem.py --check-id postmortems/
```

### 搜索报告

```bash
# 按组件搜索
uv run --with pyyaml python3 scripts/search_postmortems.py postmortems/ --components api-gateway

# 按严重级别搜索
uv run --with pyyaml python3 scripts/search_postmortems.py postmortems/ --severity P0,P1

# 按标签搜索
uv run --with pyyaml python3 scripts/search_postmortems.py postmortems/ --tags database,timeout

# 全文搜索
uv run --with pyyaml python3 scripts/search_postmortems.py postmortems/ --text "memory leak"

# JSON 输出
uv run --with pyyaml python3 scripts/search_postmortems.py postmortems/ --format json
```

### 检测冲突

```bash
# 检测所有冲突
uv run --with pyyaml python3 scripts/detect_conflicts.py postmortems/

# 检查新报告与现有报告的冲突
uv run --with pyyaml python3 scripts/detect_conflicts.py postmortems/ --new new-report.md
```

### 聚合分析

```bash
# 按根因类别聚合
uv run --with pyyaml python3 scripts/aggregate_lessons.py postmortems/ --by category

# 按组件聚合
uv run --with pyyaml python3 scripts/aggregate_lessons.py postmortems/ --by component

# 趋势分析
uv run --with pyyaml python3 scripts/aggregate_lessons.py postmortems/ --trends --period quarterly

# 识别重复模式
uv run --with pyyaml python3 scripts/aggregate_lessons.py postmortems/ --patterns
```

## 根因分类

| 类别 | 描述 |
|------|------|
| `code-bug` | 代码逻辑错误 |
| `process-change` | 部署/发布流程问题 |
| `scaling-issue` | 容量/负载问题 |
| `architectural-misalignment` | 架构设计局限 |
| `dependency-failure` | 外部依赖故障 |
| `observability-gap` | 监控/告警不足 |
| `configuration-error` | 配置错误 |
| `human-error-systemic` | 流程缺陷导致的人为失误 |

## 严重级别

| 级别 | 描述 |
|------|------|
| P0 | 严重 - 全面故障、数据丢失、安全事件 |
| P1 | 高 - 显著降级、大量用户受影响 |
| P2 | 中 - 部分故障、有临时解决方案 |
| P3 | 低 - 轻微问题、有限影响 |
| P4 | 最小 - 无用户影响、仅内部 |

## 许可

MIT
