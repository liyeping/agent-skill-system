---
name: debugging
description: Use when encountering bugs, errors, or unexpected behavior that needs investigation
description_zh: 当你遇到Bug、报错、异常行为需要排查时使用——系统性定位根因
version: 1.0.0
author: Agent Skill System
tags: [debugging, troubleshooting, diagnostics]
priority: 12
---

# Systematic Debugging

## The Golden Rule

**Understand the bug BEFORE you fix it.**

Most debugging time is wasted on fixing symptoms instead of root causes.

## 4-Phase Process

### Phase 1: Reproduce

Before anything else, create a minimal reproduction:

```python
# Good: minimal reproduction
def test_repro():
    result = process_order(Order(items=[], coupon=None))
    assert result.total == 0  # ❌ Fails with TypeError

# Bad: don't start here
app.run()  # Full app, 1000 lines of setup
```

Checklist:
- [ ] Can I trigger the bug consistently?
- [ ] Do I have exact input values that cause it?
- [ ] Is my reproduction as small as possible?

### Phase 2: Isolate

Narrow down the exact point of failure:

1. **Binary search the code:** Comment out half the logic — does the bug still occur?
2. **Check assumptions:** Is the data what you think it is? Add `print()` or debugger breakpoints.
3. **Trace the stack:** Walk backwards from the error to find the FIRST place things went wrong.

```python
# Add assertion guards to catch bad state early
def process_order(order):
    assert order is not None, "order must not be None"
    assert order.items is not None, "order.items must not be None"
    # ...
```

### Phase 3: Understand

Once isolated, ask:

1. **What exactly is wrong?** Wrong value? Wrong type? Wrong timing?
2. **Why did it happen?** Trace the data flow backwards.
3. **Why wasn't it caught earlier?** Missing test? Missing validation?

Document your finding before fixing:
```
Root cause: process_order() doesn't handle null coupon.
Caller (checkout.py:142) passes request.coupon without null check.
No input validation on the coupon parameter.
```

### Phase 4: Fix

Now write the fix:

1. **Write a test** that reproduces the bug (TDD!)
2. **Fix the root cause**, not the symptom
3. **Add guard rails** so it can't happen again:
   - Input validation at boundaries
   - Type hints
   - Assertions for invariants
4. **Check for similar bugs** in nearby code

## Debugging Tools by Language

| Language | Debugger | How to start |
|----------|----------|--------------|
| Python | `pdb` / `debugpy` | `breakpoint()` in code |
| JavaScript | Chrome DevTools | `node --inspect-brk script.js` |
| Go | Delve | `dlv debug main.go` |
| Rust | GDB/LLDB | `rust-gdb target/debug/binary` |

## When to Ask for Help

Ask for help when:
- You've been stuck for 30+ minutes
- You've tried 3 different approaches
- The bug is in code you didn't write and can't understand

When asking, always provide:
1. Minimal reproduction code
2. Expected vs actual behavior
3. What you've already tried
4. Environment details (OS, versions, dependencies)
