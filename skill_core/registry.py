"""
Agent Skill System — Registry

Discovers, loads, indexes, and matches skills from one or more
skill directories on the filesystem.
"""

import logging
import re
from pathlib import Path
from typing import Optional

from .frontmatter import Skill, parse_skill, validate_skill

logger = logging.getLogger(__name__)

# Tokenizer noise words
_NOISE = {
    "the", "a", "an", "is", "and", "or", "for", "in", "on", "to",
    "use", "when", "this", "that", "with", "your", "it", "be", "of",
    "doing", "need", "help", "my", "has", "you", "can", "get", "are",
    "will", "all", "not", "but", "how", "from",
}


class SkillRegistry:
    """
    Central registry for all loaded skills.

    Usage:
        registry = SkillRegistry()
        registry.discover("./skills")
        skill = registry.match("I need to review this PR")
    """

    def __init__(self):
        self._skills: dict[str, Skill] = {}
        self._by_tag: dict[str, list[Skill]] = {}
        self._dirs: list[Path] = []
        self._llm_matcher = None  # Optional LLMMatcher instance

    def attach_llm_matcher(self, llm_matcher) -> None:
        """Attach an LLM-driven matcher for cross-language matching fallback."""
        self._llm_matcher = llm_matcher
        llm_matcher.set_registry(self)

    # ---- Discovery ----

    def discover(self, skills_dir: str | Path) -> int:
        """Walk a directory tree looking for SKILL.md files. Returns count loaded."""
        root = Path(skills_dir).expanduser().resolve()
        if not root.exists():
            logger.warning(f"Skills directory not found: {root}")
            return 0

        self._dirs.append(root)
        count = 0

        for skill_md in root.rglob("SKILL.md"):
            try:
                skill = self._load_one(skill_md)
                self._index(skill)
                count += 1
                logger.info(f"Loaded skill: {skill.name} from {skill_md}")
            except ValueError as e:
                logger.warning(f"Skipping {skill_md}: {e}")

        return count

    def _load_one(self, path: Path) -> Skill:
        content = path.read_text(encoding="utf-8")
        skill = parse_skill(content, path)
        issues = validate_skill(skill)
        if issues:
            for issue in issues:
                logger.warning(f"Skill '{skill.name}' validation: {issue}")
        return skill

    def _index(self, skill: Skill) -> None:
        existing = self._skills.get(skill.name)
        if existing and existing.frontmatter.priority >= skill.frontmatter.priority:
            return
        self._skills[skill.name] = skill
        for tag in skill.frontmatter.tags:
            tag_lower = tag.lower()
            self._by_tag.setdefault(tag_lower, []).append(skill)

    # ---- Lookup ----

    def get(self, name: str) -> Optional[Skill]:
        return self._skills.get(name)

    def by_tag(self, tag: str) -> list[Skill]:
        return self._by_tag.get(tag.lower(), [])

    def list_all(self) -> list[Skill]:
        return sorted(
            self._skills.values(),
            key=lambda s: s.frontmatter.priority,
            reverse=True,
        )

    # ---- Matching ----

    def match(self, context: str, strategy: str = "auto") -> Optional[Skill]:
        """
        Find the best matching skill for a given context string.

        Args:
            context: The user's message or task description
            strategy:
                - "auto": Try keyword first, fall back to LLM if available
                - "keyword": Force keyword-based matching
                - "llm": Force LLM-based matching

        Returns:
            Best matching Skill, or None if nothing matches.
        """
        context_lower = context.lower()

        # Phase 1: Exact name match (strongest signal, always try first)
        for name, skill in self._skills.items():
            if name.lower() in context_lower:
                return skill

        # Phase 2: Scored keyword matching
        scored = self._score_all(context_lower)

        # If keyword finds a match, return it (unless user forced LLM)
        if scored and scored[0][0] > 0 and strategy != "llm":
            return scored[0][1]

        # Phase 3: LLM fallback (if configured)
        if strategy in ("auto", "llm") and self._llm_matcher is not None:
            logger.debug("Keyword match missed, trying LLM matcher...")
            llm_result = self._llm_matcher.match(context)
            if llm_result is not None:
                return llm_result
            # If LLM was explicitly requested and returned None, don't fall through
            if strategy == "llm":
                return None

        # Return best keyword match if any (even weak)
        if scored and scored[0][0] > 0:
            return scored[0][1]

        return None

    def match_all(self, context: str, top_n: int = 3) -> list[Skill]:
        scored = self._score_all(context.lower())
        return [s for _, s in scored[:top_n] if _ > 0]

    def _score_all(self, context_lower: str) -> list[tuple[float, Skill]]:
        scored = [(self._score_one(s, context_lower), s) for s in self._skills.values()]
        scored.sort(key=lambda x: (x[0], x[1].frontmatter.priority), reverse=True)
        return scored

    def _score_one(self, skill: Skill, context_lower: str) -> float:
        fm = skill.frontmatter
        ctx_tokens = set(self._tokenize(context_lower))

        # Collect skill tokens from description + tags
        desc_tokens = set(self._tokenize(fm.description.lower()))
        tag_tokens = {t.lower() for t in fm.tags}
        skill_tokens = desc_tokens | tag_tokens

        if not skill_tokens:
            return 0.0

        # 1. Exact token overlap (Jaccard)
        overlap = skill_tokens & ctx_tokens
        union = skill_tokens | ctx_tokens
        exact_score = (len(overlap) / len(union)) * 100 if union else 0

        # 2. Partial/substring match bonus ("debug" ↔ "debugging")
        partial_bonus = 0.0
        for st in skill_tokens:
            for ct in ctx_tokens:
                if st in ct or ct in st:
                    partial_bonus += 5.0

        # 3. Name in context (strong signal)
        name_bonus = 30.0 if fm.name.lower() in context_lower else 0.0

        # 4. Priority bonus — only when there's an actual content match
        content_match = exact_score > 0 or partial_bonus > 0 or name_bonus > 0
        priority_bonus = fm.priority * 5 if content_match else 0

        return exact_score + partial_bonus + name_bonus + priority_bonus

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        tokens = re.split(r'[^a-z0-9]+', text)
        return [t for t in tokens if t and t not in _NOISE and len(t) > 1]

    # ---- Stats ----

    @property
    def count(self) -> int:
        return len(self._skills)

    def stats(self) -> dict:
        return {
            "total_skills": len(self._skills),
            "total_tags": len(self._by_tag),
            "directories": [str(d) for d in self._dirs],
            "skills": [
                {"name": s.name, "version": s.frontmatter.version,
                 "tags": s.frontmatter.tags}
                for s in sorted(self._skills.values(), key=lambda x: x.name)
            ],
        }
