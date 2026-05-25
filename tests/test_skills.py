"""
Tests for the Agent Skill System.
Run: pytest tests/ -v
"""

import tempfile
from pathlib import Path
from textwrap import dedent

import pytest

from skill_core.frontmatter import (
    Skill,
    SkillFrontmatter,
    parse_skill,
    validate_skill,
)
from skill_core.registry import SkillRegistry
from skill_core.executor import SkillExecutor


# ---- Helpers ----

def _make_skill_md(name, description, body, **extras):
    """Helper to create SKILL.md content string."""
    header = f"name: {name}\ndescription: {description}\n"
    for k, v in extras.items():
        if isinstance(v, list):
            items = ", ".join(v)
            header += f"{k}: [{items}]\n"
        else:
            header += f"{k}: {v}\n"
    return f"---\n{header}---\n\n{body}"


def _write_skill(skills_dir, name, description, body, **extras):
    """Write a SKILL.md to skills_dir/name/SKILL.md."""
    skill_dir = Path(skills_dir) / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    content = _make_skill_md(name, description, body, **extras)
    (skill_dir / "SKILL.md").write_text(content)


def _mk_registry(*skill_specs):
    """
    Create a SkillRegistry from skill specs.
    Each spec: (name, description, body) or (name, description, body, extras_dict)
    """
    tmp = Path(tempfile.mkdtemp(prefix="skill_test_"))
    for spec in skill_specs:
        name = spec[0]
        desc = spec[1]
        body = spec[2]
        kwargs = spec[3] if len(spec) > 3 else {}
        _write_skill(tmp, name, desc, body, **kwargs)

    registry = SkillRegistry()
    registry.discover(str(tmp))
    return registry


# ---- Frontmatter Tests ----

class TestParseSkill:
    def test_basic_parse(self):
        content = _make_skill_md(
            "my-skill",
            "Use when doing something specific",
            "# My Skill\n\nInstructions here."
        )
        skill = parse_skill(content, Path("/tmp/test/SKILL.md"))

        assert skill.name == "my-skill"
        assert skill.description == "Use when doing something specific"
        assert "# My Skill" in skill.body
        assert skill.source_path == Path("/tmp/test/SKILL.md")

    def test_missing_frontmatter(self):
        with pytest.raises(ValueError, match="must start with '---'"):
            parse_skill("No frontmatter here", Path("/tmp/SKILL.md"))

    def test_missing_name(self):
        content = "---\ndescription: test\n---\n\nBody"
        with pytest.raises(ValueError, match="Missing required 'name'"):
            parse_skill(content, Path("/tmp/SKILL.md"))

    def test_missing_description(self):
        content = "---\nname: test\n---\n\nBody"
        with pytest.raises(ValueError, match="Missing required 'description'"):
            parse_skill(content, Path("/tmp/SKILL.md"))

    def test_empty_body(self):
        content = "---\nname: test\ndescription: use when testing\n---\n\n"
        with pytest.raises(ValueError, match="body is empty"):
            parse_skill(content, Path("/tmp/SKILL.md"))

    def test_name_too_long(self):
        long_name = "a" * 65
        content = _make_skill_md(long_name, "desc", "body")
        with pytest.raises(ValueError, match="too long"):
            parse_skill(content, Path("/tmp/SKILL.md"))

    def test_tags_and_priority(self):
        content = _make_skill_md(
            "my-skill", "Use when testing", "# Body",
            tags=["test", "example"], priority=10, requires=["other-skill"],
        )
        skill = parse_skill(content, Path("/tmp/SKILL.md"))
        assert skill.frontmatter.tags == ["test", "example"]
        assert skill.frontmatter.priority == 10
        assert skill.frontmatter.requires == ["other-skill"]


class TestValidateSkill:
    def test_valid_skill(self):
        skill = Skill(
            frontmatter=SkillFrontmatter(
                name="my-skill", description="Use when testing", tags=["test"],
            ),
            body="Some body", source_path=Path("/tmp/SKILL.md"),
        )
        assert validate_skill(skill) == []

    def test_description_not_starting_with_use_when(self):
        skill = Skill(
            frontmatter=SkillFrontmatter(name="my-skill", description="Does stuff"),
            body="Body", source_path=Path("/tmp/SKILL.md"),
        )
        issues = validate_skill(skill)
        assert any("Use when" in i for i in issues)

    def test_invalid_name_format(self):
        skill = Skill(
            frontmatter=SkillFrontmatter(
                name="My Bad Name!", description="Use when testing"
            ),
            body="Body", source_path=Path("/tmp/SKILL.md"),
        )
        issues = validate_skill(skill)
        assert any("lowercase" in i for i in issues)


# ---- Registry Tests ----

class TestRegistry:
    def test_discover_and_list(self):
        registry = _mk_registry(
            ("skill-a", "Use when A", "# Body A"),
            ("skill-b", "Use when B", "# Body B"),
        )
        assert registry.count == 2
        names = {s.name for s in registry.list_all()}
        assert names == {"skill-a", "skill-b"}

    def test_get_by_name(self):
        registry = _mk_registry(
            ("my-skill", "Use when testing", "# Body"),
        )
        assert registry.get("my-skill") is not None
        assert registry.get("nonexistent") is None

    def test_by_tag(self):
        registry = _mk_registry(
            ("skill-a", "Use when A", "Body", {"tags": ["review"]}),
            ("skill-b", "Use when B", "Body", {"tags": ["review", "test"]}),
        )
        assert len(registry.by_tag("review")) == 2
        assert len(registry.by_tag("test")) == 1


class TestMatching:
    def test_exact_name_match(self):
        registry = _mk_registry(
            ("code-review", "Use when reviewing PRs", "Body",
             {"tags": ["review"]}),
            ("debugging", "Use when debugging bugs", "Body",
             {"tags": ["debug"]}),
        )
        result = registry.match("please review my code")
        assert result is not None
        assert result.name == "code-review"

    def test_tag_match(self):
        registry = _mk_registry(
            ("skill-x", "Use when doing X tasks", "Body",
             {"tags": ["debug"]}),
        )
        result = registry.match("I need help debugging this error")
        assert result is not None
        assert result.name == "skill-x"

    def test_no_match(self):
        registry = _mk_registry(
            ("skill-x", "Use when doing X", "Body", {"tags": ["x"]}),
        )
        assert registry.match("completely unrelated topic") is None

    def test_priority_tiebreaker(self):
        registry = _mk_registry(
            ("low-pri", "Use when doing code stuff", "Body",
             {"tags": ["code"], "priority": 0}),
            ("high-pri", "Use when doing code review", "Body",
             {"tags": ["code"], "priority": 20}),
        )
        result = registry.match("help with code")
        assert result is not None
        assert result.name == "high-pri"


# ---- Executor Tests ----

class TestExecutor:
    def test_load_single_skill(self):
        registry = _mk_registry(
            ("my-skill", "Use when testing", "# Hello\n\nWorld."),
        )
        executor = SkillExecutor(registry)
        skill = registry.get("my-skill")
        output = executor.load(skill)
        assert "Skill: my-skill" in output
        assert "Use when testing" in output
        assert "# Hello" in output
        assert "**Active Skills:** my-skill" in output

    def test_dependency_chain(self):
        registry = _mk_registry(
            ("base-skill", "Use when base", "# Base"),
            ("derived-skill", "Use when derived", "# Derived",
             {"requires": ["base-skill"]}),
        )
        executor = SkillExecutor(registry)
        skill = registry.get("derived-skill")
        output = executor.load(skill)
        base_pos = output.index("Skill: base-skill")
        derived_pos = output.index("Skill: derived-skill")
        assert base_pos < derived_pos

    def test_match_and_load(self):
        registry = _mk_registry(
            ("code-review", "Use when reviewing pull requests", "# Review Guide"),
        )
        executor = SkillExecutor(registry)
        result = executor.match_and_load("I need to review this PR")
        assert result is not None
        assert "code-review" in result
        assert "# Review Guide" in result

    def test_no_match_returns_none(self):
        registry = _mk_registry(
            ("skill-a", "Use when doing A", "Body"),
        )
        executor = SkillExecutor(registry)
        assert executor.match_and_load("something about Z") is None


# ---- Integration Test ----

class TestIntegration:
    def test_full_workflow(self):
        registry = _mk_registry(
            ("code-review", "Use when reviewing pull requests or code changes",
             "# Code Review\n## Checklist\n1. Architecture\n2. Line review\n3. Tests",
             {"tags": ["code", "review", "quality"], "priority": 10}),
            ("debugging", "Use when encountering bugs or errors",
             "# Debugging\n## Process\n1. Reproduce\n2. Isolate\n3. Fix",
             {"tags": ["debugging", "troubleshooting"], "priority": 12}),
        )
        executor = SkillExecutor(registry)

        # code review request
        result = executor.match_and_load("please review my PR")
        assert result is not None
        assert "code-review" in result
        assert "Architecture" in result

        # debugging request
        result = executor.match_and_load("I found a strange bug")
        assert result is not None
        assert "debugging" in result
        assert "Reproduce" in result

        # unrelated
        assert executor.match_and_load("what's the weather like?") is None


# ---- LLM Matcher Tests ----

from skill_core.llm_matcher import LLMMatcher, mock_llm_call


class TestLLMMatcher:
    def test_chinese_code_review(self):
        """中文 "审查代码" 应该匹配 code-review"""
        registry = _mk_registry(
            ("code-review", "Use when reviewing pull requests or code changes",
             "# Review Guide",
             {"tags": ["review"], "description_zh": "审查代码时使用"}),
            ("debugging", "Use when encountering bugs or errors",
             "# Debug Guide",
             {"tags": ["debug"], "description_zh": "排查Bug时使用"}),
        )
        matcher = LLMMatcher(mock_llm_call)
        registry.attach_llm_matcher(matcher)

        result = registry.match("帮我审查一下这个PR", strategy="llm")
        assert result is not None
        assert result.name == "code-review"

    def test_chinese_debugging(self):
        """中文 "排查错误" 应该匹配 debugging"""
        registry = _mk_registry(
            ("code-review", "Use when reviewing PRs", "# Review",
             {"description_zh": "审查代码"}),
            ("debugging", "Use when encountering bugs", "# Debug",
             {"description_zh": "排查Bug时使用"}),
        )
        matcher = LLMMatcher(mock_llm_call)
        registry.attach_llm_matcher(matcher)

        result = registry.match("生产环境有个报错需要排查", strategy="llm")
        assert result is not None
        assert result.name == "debugging"

    def test_chinese_research(self):
        """中文 "调研" 应该匹配 web-research"""
        registry = _mk_registry(
            ("web-research", "Use when researching topics", "# Research",
             {"description_zh": "网络调研时使用"}),
            ("code-review", "Use when reviewing PRs", "# Review",
             {"description_zh": "审查代码"}),
        )
        matcher = LLMMatcher(mock_llm_call)
        registry.attach_llm_matcher(matcher)

        result = registry.match("调研一下最新的AI框架", strategy="llm")
        assert result is not None
        assert result.name == "web-research"

    def test_auto_strategy_falls_back_to_keyword(self):
        """auto 策略：英文输入关键词命中，不走 LLM"""
        registry = _mk_registry(
            ("code-review", "Use when reviewing pull requests", "# Review"),
        )
        matcher = LLMMatcher(mock_llm_call)
        registry.attach_llm_matcher(matcher)

        # 英文输入关键词能命中
        result = registry.match("review my pull request", strategy="auto")
        assert result is not None
        assert result.name == "code-review"

    def test_auto_strategy_llm_fallback(self):
        """auto 策略：中文输入关键词未命中，走 LLM fallback"""
        registry = _mk_registry(
            ("code-review", "Use when reviewing PRs", "# Review",
             {"description_zh": "审查代码"}),
        )
        matcher = LLMMatcher(mock_llm_call)
        registry.attach_llm_matcher(matcher)

        # 中文输入关键词不会命中 → LLM fallback
        result = registry.match("审查PR", strategy="auto")
        assert result is not None
        assert result.name == "code-review"

    def test_llm_no_match(self):
        """LLM 对无关输入返回 None"""
        registry = _mk_registry(
            ("code-review", "Use when reviewing PRs", "# Review"),
        )
        matcher = LLMMatcher(mock_llm_call)
        registry.attach_llm_matcher(matcher)

        result = registry.match("今天天气怎么样", strategy="llm")
        assert result is None

    def test_mock_llm_keyword_map(self):
        """mock_llm_call 的中文关键词映射"""
        assert mock_llm_call("审查代码") == "code-review"
        assert mock_llm_call("调试bug") == "debugging"
        assert mock_llm_call("单元测试") == "test-driven-dev"
        assert mock_llm_call("学术研究") == "web-research"
        assert mock_llm_call("天气") == "NONE"


class TestHybridMatcher:
    def test_keyword_first_llm_fallback(self):
        from skill_core.llm_matcher import HybridMatcher

        registry = _mk_registry(
            ("code-review", "Use when reviewing pull requests", "# Review",
             {"description_zh": "审查代码"}),
            ("debugging", "Use when encountering bugs", "# Debug",
             {"description_zh": "排查Bug"}),
        )
        llm = LLMMatcher(mock_llm_call)

        hybrid = HybridMatcher(registry, llm)

        # 关键词能命中 → 不调 LLM
        result = hybrid.match("review my PR")
        assert result is not None
        assert result.name == "code-review"

        # 关键词不能命中 → LLM fallback
        result = hybrid.match("帮我排查一个Bug")
        assert result is not None
        assert result.name == "debugging"

        # 都命中不了 → None
        result = hybrid.match("吃了吗")
        assert result is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
