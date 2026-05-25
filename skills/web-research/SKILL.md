---
name: web-research
description: Use when researching topics on the web, gathering information, or fact-checking claims
description_zh: 当你需要网络调研、收集信息、事实核查时使用——确保信息来源可靠
version: 1.0.0
author: Agent Skill System
tags: [research, web, search, fact-checking]
priority: 8
requires: [debugging]
---

# Web Research Skill

## When to Use

- Researching a technical topic before implementing
- Fact-checking claims or documentation
- Gathering competitive intelligence
- Finding documentation, APIs, or examples

## Research Process

### Step 1: Define the Question

Before searching, write down exactly what you need to know:

```
Question: How does gRPC handle connection pooling in Python?
Context: Building a microservice with async gRPC calls
Constraints: Must work with asyncio, Python 3.11+
```

### Step 2: Search Strategy

| Priority | Source | Best For |
|----------|--------|----------|
| 1 | Official docs | API references, getting started |
| 2 | GitHub Issues | Known bugs, workarounds |
| 3 | Stack Overflow | Common problems, patterns |
| 4 | Blog posts | Tutorials, real-world examples |
| 5 | Source code | Undocumented behavior |

**Always prefer primary sources** (docs, source code) over secondary sources (blog posts summarizing docs).

### Step 3: Evaluate Sources

For each source, check:
- [ ] **Date:** Is it recent? (for fast-moving tech: < 1 year)
- [ ] **Author:** Who wrote it? Are they credible?
- [ ] **Evidence:** Do they cite sources or show working code?
- [ ] **Bias:** Is this marketing? Is there a conflict of interest?

### Step 4: Synthesize

Don't just collect links. Produce actionable output:

```
## gRPC Connection Pooling in Python (May 2026)

### Official approach
grpcio 1.60+ supports `grpc.aio.insecure_channel` with built-in
subchannel pooling. Default pool size = 4 connections per address.

### Key finding
For high-throughput services, increase pool to sqrt(concurrent_requests).
Set via: `options=[('grpc.use_local_subchannel_pool', 1)]`

### Watch out for
- Subchannel pools are NOT shared across channels
- Deadline propagation can cause cascading timeouts
- Channel.close() is async — must await it

### Sources
- [grpc/grpc#29132](https://github.com/grpc/grpc/issues/29132)
- [grpc.io/docs/languages/python/](https://grpc.io/docs/languages/python/)
```

## Fact-Checking Checklist

Before claiming something as fact:
1. Find the original source (not a tweet about a blog about a paper)
2. Read the actual paper/PR/commit, not just the abstract
3. Check if there's a counter-argument or known limitation
4. If unsure, qualify: "According to..." not "This is..."

## Pitfalls

- **Confirmation bias:** Searching for evidence that supports your existing belief
- **Recency bias:** Assuming the newest post is the most accurate
- **SEO spam:** Top Google results for tech topics are often AI-generated garbage
- **Outdated info:** A 2023 blog about a 2026 API is probably wrong
