"""
Agent Skill System — LLM Matcher

LLM-driven skill matching for cross-language support.
When keyword matching fails (e.g. Chinese → English skills),
the LLM matcher uses semantic understanding to find the right skill.

This mirrors how Hermes Agent and OpenClaw work:
  - The agent's system prompt includes a summary of all available skills
  - The LLM reads the user's message (any language) and decides which skill to load
  - The LLM calls skill_view(name) to load the full skill content

Usage:
    from skill_core.llm_matcher import LLMMatcher

    def my_llm(prompt: str) -> str:
        # Call your LLM provider
        return openai.chat(prompt)

    matcher = LLMMatcher(llm_call=my_llm)
    registry.matcher = matcher  # Swap in the LLM matcher
"""

import json
import logging
from typing import Callable, Optional

from .frontmatter import Skill
from .registry import SkillRegistry

logger = logging.getLogger(__name__)

# Type for a callable that takes a prompt string and returns a response string
LLMCallable = Callable[[str], str]


class LLMMatcher:
    """
    Uses an LLM to match user messages to skills via semantic understanding.

    This is the "smart matcher" — it works across languages and understands
    paraphrased intent. It's what Hermes Agent uses under the hood.

    The keyword matcher is fast and free (no API call). The LLM matcher is
    accurate and language-agnostic (but costs an API call per match).

    Design choice: both matchers implement the same interface (a `match` method),
    so you can swap them at runtime or chain them: try keyword first, fall back to LLM.
    """

    # Prompt template for skill matching
    MATCH_PROMPT = """You are a skill matching system for an AI agent. Your job is to select the single most relevant skill for the user's request.

## Available Skills
{skills_summary}

## User Request
{user_message}

## Instructions
1. Read the user's request carefully (it may be in any language — Chinese, English, etc.)
2. Understand what the user is trying to accomplish
3. Select the ONE skill that best matches their intent
4. If no skill is relevant, respond with "NONE"

Respond with ONLY the skill name (e.g. "code-review") or "NONE". No other text."""

    def __init__(self, llm_call: LLMCallable):
        """
        Args:
            llm_call: A function that takes a prompt string and returns LLM response.
                      Signature: def my_llm(prompt: str) -> str
        """
        self._llm = llm_call
        self._registry: Optional[SkillRegistry] = None

    def set_registry(self, registry: SkillRegistry) -> None:
        """Bind to a registry so we can look up skills."""
        self._registry = registry

    def match(self, context: str) -> Optional[Skill]:
        """
        Match a user message to a skill using LLM semantic understanding.

        Returns the matched Skill, or None if no match.
        """
        if self._registry is None:
            raise RuntimeError("LLMMatcher not bound to a SkillRegistry. Call set_registry() first.")

        if not self._registry._skills:
            return None

        # Build the skills summary for the prompt
        skills_summary = self._build_skills_summary()

        # Construct the prompt
        prompt = self.MATCH_PROMPT.format(
            skills_summary=skills_summary,
            user_message=context,
        )

        # Ask the LLM
        try:
            response = self._llm(prompt).strip()
            logger.info(f"LLM matcher response: '{response}' for context: '{context[:80]}...'")
        except Exception as e:
            logger.error(f"LLM call failed, falling back: {e}")
            return None

        # Parse the response
        skill_name = self._parse_response(response)
        if skill_name is None:
            return None

        # Look up the skill
        skill = self._registry.get(skill_name)
        if skill is None:
            logger.warning(f"LLM returned unknown skill: '{skill_name}'")
            return None

        return skill

    def _build_skills_summary(self) -> str:
        """Build a compact summary of all available skills for the LLM prompt."""
        lines = []
        for skill in sorted(self._registry.list_all(), key=lambda s: s.name):
            fm = skill.frontmatter
            tags_str = ", ".join(fm.tags) if fm.tags else ""
            lines.append(
                f"- **{fm.name}**: {fm.description}\n"
                f"  Tags: [{tags_str}]"
                + (f"\n  中文: {fm.extras.get('description_zh', '')}" if fm.extras.get('description_zh') else "")
            )
        return "\n".join(lines)

    def _parse_response(self, response: str) -> Optional[str]:
        """Parse the LLM's response to extract the skill name."""
        # Normalize
        name = response.strip().strip('"').strip("'")

        if name.upper() == "NONE":
            return None

        # Some LLMs add extra text — try to extract just the name
        # Pattern: look for known skill names in the response
        if self._registry:
            for skill_name in self._registry._skills:
                if skill_name.lower() in name.lower():
                    return skill_name

        # Fallback: use the raw response if it looks like a valid name
        if name and len(name) < 64 and " " not in name:
            return name

        logger.warning(f"Could not parse LLM response: '{response}'")
        return None


class HybridMatcher:
    """
    Two-stage matcher: try fast keyword match first, fall back to LLM.

    This is the recommended approach for production:
    - 90% of cases: keyword match (fast, free)
    - 10% of cases: LLM match (cross-language, complex intent)
    """

    def __init__(
        self,
        keyword_matcher,  # SkillRegistry (has .match method)
        llm_matcher: LLMMatcher,
    ):
        self._keyword = keyword_matcher
        self._llm = llm_matcher
        # Bind the LLM matcher to the keyword matcher's skill list
        if hasattr(keyword_matcher, '_skills'):
            llm_matcher.set_registry(keyword_matcher)

    def match(self, context: str) -> Optional[Skill]:
        """Try keyword first, then LLM fallback."""
        # Stage 1: Fast keyword match
        result = self._keyword.match(context)
        if result is not None:
            logger.debug(f"Hybrid: keyword match → {result.name}")
            return result

        # Stage 2: LLM semantic match
        logger.debug("Hybrid: keyword missed, trying LLM...")
        return self._llm.match(context)


def mock_llm_call(prompt: str) -> str:
    """
    A mock LLM for testing without API calls.
    Uses simple keyword matching on Chinese + English.

    Only searches the USER MESSAGE portion of the prompt,
    not the skills summary (to avoid false matches).
    """
    # Extract just the user message from the prompt (stop at ## Instructions)
    marker = "## User Request\n"
    idx = prompt.find(marker)
    if idx >= 0:
        user_msg = prompt[idx + len(marker):]
        # Stop at the next section header
        end_marker = user_msg.find("## Instructions")
        if end_marker >= 0:
            user_msg = user_msg[:end_marker]
        user_msg = user_msg.strip().lower()
    else:
        user_msg = prompt.lower()

    # Map common Chinese/English phrases to skills
    chinese_map = {
        "审查": "code-review",
        "review": "code-review",
        "pr": "code-review",
        "pull request": "code-review",
        "bug": "debugging",
        "bug修复": "debugging",
        "调试": "debugging",
        "debugging": "debugging",
        "debug": "debugging",
        "报错": "debugging",
        "错误": "debugging",
        "排查": "debugging",
        "测试": "test-driven-dev",
        "tdd": "test-driven-dev",
        "单元测试": "test-driven-dev",
        "test": "test-driven-dev",
        "研究": "web-research",
        "research": "web-research",
        "调研": "web-research",
        "搜索": "web-research",
        "search": "web-research",
    }

    for keyword, skill_name in chinese_map.items():
        if keyword in user_msg:
            return skill_name

    return "NONE"
