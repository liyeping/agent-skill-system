"""
Agent Skill System

A portable, framework-agnostic Agent Skill System that implements
the agentskills.io standard.

Core components:
- SkillRegistry: Discover, load, index, and match skills
- SkillExecutor: Load matched skills into agent context
- LLMMatcher: LLM-driven cross-language skill matching
- SkillFrontmatter / Skill: Data model for skill files

Quick Start:
    from skill_core import SkillRegistry, SkillExecutor, LLMMatcher

    registry = SkillRegistry()
    registry.discover("./skills")

    # Optional: attach LLM matcher for cross-language support
    from skill_core.llm_matcher import mock_llm_call
    registry.attach_llm_matcher(LLMMatcher(mock_llm_call))

    executor = SkillExecutor(registry)
    context = executor.match_and_load("帮我审查一下这个PR")  # Works in Chinese!
"""

from .frontmatter import Skill, SkillFrontmatter, parse_skill, validate_skill
from .registry import SkillRegistry
from .executor import SkillExecutor
from .llm_matcher import LLMMatcher, HybridMatcher, mock_llm_call

__all__ = [
    "Skill",
    "SkillFrontmatter",
    "SkillRegistry",
    "SkillExecutor",
    "LLMMatcher",
    "HybridMatcher",
    "mock_llm_call",
    "parse_skill",
    "validate_skill",
]
__version__ = "1.1.0"
