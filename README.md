# Agent Skill System

> 一个轻量、可移植的 Agent Skill 系统，符合 [agentskills.io](https://agentskills.io) 标准。

## 快速开始

```bash
pip install -r requirements.txt
python examples/chat_demo.py
```

## 运行测试

```bash
pytest tests/ -v   # 30 tests, 100% passing

# 测试 LLM 匹配（中文→skill）
pytest tests/test_skills.py -k "chinese or llm" -v
```

## 核心概念

### Skill 是什么？

Skill 是一个包含 `SKILL.md` 的文件夹。`SKILL.md` 有 YAML frontmatter 和 Markdown 正文：

```markdown
---
name: my-skill
description: Use when [触发条件]
description_zh: 当用户需要 [中文触发条件] 时使用
tags: [tag1, tag2]
priority: 10
---

# 指令内容
```

### 匹配流程

```
用户输入 → SkillRegistry.match(strategy="auto")
    │
    ├─ Phase 1: 精确名称匹配    → "code-review"
    ├─ Phase 2: Jaccard 关键词重叠 + 子串评分
    ├─ Phase 3: LLM 语义匹配 (仅当 Phase 2 未命中)
    │            ├─ 注入 Skills 摘要 (含 description_zh)
    │            └─ LLM 返回 skill name 或 "NONE"
    ├─ Phase 4: 弱关键词兜底
    │
    ▼
SkillExecutor.load()
    │
    ├─ 解析依赖链
    └─ 格式化 Prompt Injection
```

**三种策略：**
| 策略 | 说明 | 中文支持 |
|------|------|----------|
| `auto`（默认） | 关键词优先，未命中 → LLM 兜底 | ✅ |
| `keyword` | 纯关键词匹配，零 API 调用 | ❌ |
| `llm` | 纯 LLM 语义匹配 | ✅ |

## API

```python
from skill_core import SkillRegistry, SkillExecutor
from skill_core import LLMMatcher, HybridMatcher, mock_llm_call

registry = SkillRegistry()
registry.discover("./skills")          # 发现所有 SKILL.md

# ── 关键词匹配（默认） ──
executor = SkillExecutor(registry)
prompt = executor.match_and_load("review my PR")

# ── 混合匹配：关键词优先，未命中自动 fallback LLM ──
registry.attach_llm_matcher(HybridMatcher(llm_call=mock_llm_call))
prompt = executor.match_and_load("排查 Bug", strategy="auto")

# ── 对接真实 LLM ──
def openai_call(prompt: str) -> str:
    import openai
    return openai.chat.completions.create(
        model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}]
    ).choices[0].message.content.strip()

registry.attach_llm_matcher(LLMMatcher(llm_call=openai_call))

# prompt → 可直接注入 Agent 的 System Prompt
```

## 项目结构

```
skill_core/          # 核心库
├── frontmatter.py   # YAML 解析器 + 数据模型
├── registry.py      # 注册表（发现、索引、关键词匹配）
├── executor.py      # 执行器（依赖解析、格式化）
├── llm_matcher.py   # LLM 匹配器（LLMMatcher + HybridMatcher）
└── __init__.py      # 公共导出

skills/              # 示例 Skill（含 description_zh 字段）
├── code-review/
├── test-driven-dev/
├── debugging/
└── web-research/

tests/               # 30 tests（含中文 LLM 匹配测试）
examples/            # chat_demo.py（支持 --llm 模式）
```

## LLM 语义匹配

关键词匹配依赖词形重叠（"审查 PR" 和 "reviewing PR" 在字符层面无交集），中文输入天然不可达。

**Hermes Agent 的做法**（也是本项目的方案）：把 Skill 列表注入 System Prompt，让 LLM 自己判断该加载哪个 Skill——语言无关、意图理解。

```python
# prompt 示例（LLMMatcher.MATCH_PROMPT）
## Available Skills
- code-review: 审查代码、PR 时使用
- debugging: 排查 Bug、调试时使用
- web-research: 调研、搜索技术资料时使用

## User Request
排查一下这个 NullPointerException

## Instructions
仅返回 skill name 或 "NONE"
```

**HybridMatcher 双引擎架构：**

```
用户输入 → 关键词匹配（0 成本，覆盖 90% 英文场景）
                │
        命中 ←──┼──→ 未命中 → LLM 语义匹配（跨语言，按需调用）
                │
                ▼
              返回 Skill
```

**对接真实 LLM：**

```python
def my_llm(prompt: str) -> str:
    response = openai.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content.strip()

registry.attach_llm_matcher(LLMMatcher(llm_call=my_llm))
```

## 设计哲学

本项目的设计灵感来源：

| 框架 | 定位 | Star |
|------|------|------|
| [Superpowers](https://github.com/obra/superpowers) | 方法论强制执行的 Skill 系统 | 205k |
| [Anthropic Skills](https://github.com/anthropics/skills) | 极简开放标准 | 140k |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | 自我进化的 Skill 引擎 | 166k |

详见随附的博客文章：[《从零构建 Agent Skill 系统》](https://geekshell.cn/2026/05/25/%e4%bb%8e%e9%9b%b6%e6%9e%84%e5%bb%ba-agent-skill-%e7%b3%bb%e7%bb%9f%ef%bc%9a%e8%ae%be%e8%ae%a1%e5%93%b2%e5%ad%a6%e4%b8%8e%e5%ae%9e%e6%88%98%e5%85%a8%e8%a7%a3/)

## License

MIT
