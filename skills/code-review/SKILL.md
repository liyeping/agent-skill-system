---
name: code-review
description: Use when reviewing pull requests, code changes, or merge requests to ensure quality
description_zh: 当你需要审查代码、PR、合并请求时使用——确保代码质量和规范
version: 1.0.0
author: Agent Skill System
tags: [code, review, quality, collaboration]
priority: 10
---

# Code Review Skill

## When to Use

- Reviewing pull requests or merge requests
- Examining code changes before merge
- Conducting peer code review
- Checking code quality in CI/CD pipeline

## Review Checklist

### Phase 1: Overall Understanding (2-3 minutes)
1. Read the PR description and linked issue
2. Understand what problem this solves
3. Check the PR size — if >400 lines changed, ask author to split

### Phase 2: Architecture Review
1. **Is this the right approach?** Could it be simpler?
2. **Naming matters:** Are variables, functions, classes named clearly?
3. **Single Responsibility:** Each function/class should do ONE thing
4. **Dependencies:** Are new dependencies justified? Are versions pinned?

### Phase 3: Line-by-Line Review
1. **Logic errors:** Off-by-one, null checks, edge cases
2. **Performance:** N+1 queries, unnecessary loops, blocking calls
3. **Security:** SQL injection, XSS, exposed secrets, input validation
4. **Error handling:** Are errors caught? Is error info useful?

### Phase 4: Testing
1. **Tests exist** for the new/changed behavior
2. **Tests are meaningful** — not just coverage padding
3. **Edge cases covered:** Empty input, null, max values, race conditions

## How to Leave Comments

| Prefix | Meaning | Example |
|--------|---------|---------|
| `nit:` | Minor style preference, not blocking | `nit: rename to getUserById` |
| `suggestion:` | Concrete improvement | `suggestion: use try/finally here` |
| `issue:` | Functional problem | `issue: missing null check on line 42` |
| `question:` | Genuine question | `question: why not use cache here?` |
| `praise:` | Highlight good work | `praise: clean error handling!` |

**CRITICAL RULE:** Be kind. You're reviewing code, not the person. Assume good intent.

## After Review

- Summarize 3 key findings (even if all positive)
- Clearly state: ✅ Approved / 🔄 Changes Requested / 💬 Comment Only
- If changes requested, list the blocking issues explicitly
