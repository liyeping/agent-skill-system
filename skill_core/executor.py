"""
Agent Skill System — Executor

When a skill is matched, the executor loads it into the agent's
context and provides it as structured guidance. This module handles:
- Resolving skill dependencies (requires field)
- Assembling the full context for an agent turn
- Formatting skills for prompt injection
"""

import logging
from typing import Optional

from .frontmatter import Skill
from .registry import SkillRegistry

logger = logging.getLogger(__name__)


class SkillExecutor:
    """
    Executes (loads) a matched skill into an agent's context.

    Usage:
        registry = SkillRegistry()
        registry.discover("./skills")
        executor = SkillExecutor(registry)

        skill = registry.match("review my pull request")
        if skill:
            prompt_injection = executor.load(skill)
            # Inject prompt_injection into the agent's system prompt
    """

    def __init__(self, registry: SkillRegistry):
        self.registry = registry

    def load(self, skill: Skill) -> str:
        """
        Load a skill and all its dependencies for prompt injection.

        Returns a formatted string ready to inject into the agent's system prompt.

        The output format is designed to match what coding agents expect:
        a clear, structured, actionable guide.
        """
        resolved = self._resolve_deps(skill)
        blocks = []

        for s in resolved:
            blocks.append(self._format_skill(s))

        # Add a usage hint block
        blocks.append(self._format_usage_hint(resolved))

        return "\n\n".join(blocks)

    def _resolve_deps(self, skill: Skill, visited: set | None = None) -> list[Skill]:
        """
        Resolve dependency chain, detecting circular deps.
        Returns a topological order: dependencies before dependents.
        """
        if visited is None:
            visited = set()

        if skill.name in visited:
            logger.warning(f"Circular dependency detected involving '{skill.name}'")
            return [skill]

        visited.add(skill.name)
        resolved = []

        # Load dependencies first
        for dep_name in skill.frontmatter.requires:
            dep = self.registry.get(dep_name)
            if dep:
                resolved.extend(self._resolve_deps(dep, visited.copy()))
            else:
                logger.warning(
                    f"Dependency '{dep_name}' not found for skill '{skill.name}'"
                )

        resolved.append(skill)
        return resolved

    def _format_skill(self, skill: Skill) -> str:
        """Format a single skill for prompt injection."""
        fm = skill.frontmatter

        header = f"## Skill: {fm.name}"
        meta = f"**Description:** {fm.description}"

        if fm.tags:
            meta += f"\n**Tags:** {', '.join(fm.tags)}"

        return f"{header}\n{meta}\n\n{skill.body}"

    def _format_usage_hint(self, skills: list[Skill]) -> str:
        """Add a hint about when to use these skills."""
        if not skills:
            return ""

        names = [s.name for s in skills]
        primary = skills[-1]  # The last one is the originally requested skill

        return (
            "---\n"
            f"**Active Skills:** {', '.join(names)}\n\n"
            "Follow the instructions in the skill(s) above. "
            "If the skill specifies mandatory steps (e.g. 'MANDATORY'), "
            "do not skip them.\n"
        )

    def match_and_load(self, context: str) -> Optional[str]:
        """
        One-step convenience: match a skill and format it for injection.
        Returns the formatted prompt injection, or None if no match.
        """
        skill = self.registry.match(context)
        if skill is None:
            return None

        logger.info(f"Matched '{skill.name}' for context: {context[:80]}...")
        return self.load(skill)
