---
name: test-driven-dev
description: Use when implementing any feature or bugfix, before writing implementation code
description_zh: 当你需要实现新功能或修复Bug时使用——先写测试，再看它失败，再写最小实现
version: 1.0.0
author: Agent Skill System
tags: [testing, tdd, quality, development]
priority: 15
---

# Test-Driven Development (TDD)

## The Iron Law

```
NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST
```

Write code before the test? Delete it. Start over. No exceptions.

## RED-GREEN-REFACTOR Cycle

```
  RED ────► Write a FAILING test
   │
   ▼
  Verify ─► Watch it fail (MANDATORY — never skip)
   │
   ▼
  GREEN ──► Write MINIMAL code to pass
   │
   ▼
  Verify ─► Watch it pass + all other tests still green
   │
   ▼
  REFACTOR ► Clean up while staying green
   │
   └──────► Repeat
```

## RED Phase — Write the Test First

**Good test:**
```python
def test_retries_failed_operations():
    attempts = 0
    def flaky():
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RuntimeError("fail")
        return "success"

    result = retry(flaky, max_attempts=3)

    assert result == "success"
    assert attempts == 3
```

**Bad test:**
```python
def test_retry_works():
    mock = Mock(side_effect=[Error, Error, "ok"])
    retry(mock)
    assert mock.call_count == 3
```

Requirements for a good test:
- One behavior per test
- Clear name describing what's being tested
- Use real code (avoid mocks unless absolutely necessary)
- Test the behavior, not the implementation

## Verify RED — Watch It Fail (MANDATORY)

```bash
pytest tests/test_feature.py::test_name -v
```

Confirm:
- [ ] Test fails (not errors — different!)
- [ ] Failure message is what you expected
- [ ] It fails because the feature is MISSING (not a typo)

**Test passes?** You're testing existing behavior. Fix the test.
**Test errors?** Fix the error, re-run until it fails correctly.

## GREEN Phase — Minimal Code

Write the **simplest** code that makes the test pass. Nothing more.

- Don't add features the test doesn't need
- Don't refactor other code yet
- Don't "improve" beyond the test
- YAGNI: You Aren't Gonna Need It

## Verify GREEN — Watch It Pass (MANDATORY)

```bash
pytest tests/test_feature.py -v
```

Confirm:
- [ ] New test passes
- [ ] ALL existing tests still pass
- [ ] No warnings or unexpected output

**Any test fails?** Fix the code, not the test.
**Other tests broke?** Fix immediately — don't move forward.

## REFACTOR Phase — Clean Up

Only after ALL tests pass:
- Remove duplication
- Improve names
- Extract helper functions
- Simplify logic

After each refactor, re-run tests. Stay green.

## When NOT to Use TDD

- Throwaway prototypes or experiments
- Configuration files
- Generated code
- Ask your human partner for exceptions

## Common Rationalizations (and why they're wrong)

| Rationalization | Reality |
|----------------|---------|
| "This is too simple to test" | If it's simple, the test is simple too |
| "I'll add tests later" | You won't. Studies prove this. |
| "Tests slow me down" | Debugging without tests is slower |
| "I already know it works" | Then the test passes instantly — no cost |
