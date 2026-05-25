"""
Agent Skill System — Frontmatter Parser

Parses SKILL.md files with YAML frontmatter into structured Skill objects.
Conforms to the agentskills.io specification.

Example SKILL.md:
---
name: code-review
description: Use when reviewing pull requests or code changes
version: 1.0.0
tags: [code, review, quality]
---

# Code Review Skill
...
"""

import re
import yaml
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class SkillFrontmatter:
    """Parsed YAML frontmatter from a SKILL.md file."""
    name: str
    description: str
    version: str = "1.0.0"
    author: str = ""
    tags: list[str] = field(default_factory=list)
    priority: int = 0           # Higher = matched first when multiple skills match
    requires: list[str] = field(default_factory=list)  # Other skill names this depends on

    # Raw extras the user stuffed in
    extras: dict = field(default_factory=dict)


@dataclass
class Skill:
    """A complete skill: frontmatter + body + metadata."""
    frontmatter: SkillFrontmatter
    body: str                      # Markdown body (everything after ---)
    source_path: Path              # Where the SKILL.md lives on disk

    @property
    def name(self) -> str:
        return self.frontmatter.name

    @property
    def description(self) -> str:
        return self.frontmatter.description

    def __repr__(self) -> str:
        return f"Skill(name={self.name!r}, path={self.source_path})"


# ---- Parser ----

FRONTMATTER_RE = re.compile(
    r'^---\s*\n(.*?)\n---\s*\n',
    re.DOTALL
)

MAX_DESCRIPTION_LENGTH = 1024
MAX_NAME_LENGTH = 64


def parse_skill(content: str, source_path: Path) -> Skill:
    """
    Parse a SKILL.md string into a Skill object.

    Args:
        content: Raw string content of a SKILL.md file
        source_path: Where this file lives on disk

    Returns:
        Skill object with parsed frontmatter and body

    Raises:
        ValueError: If frontmatter is missing or invalid
    """
    if not content.startswith("---"):
        raise ValueError(f"SKILL.md must start with '---': {source_path}")

    match = FRONTMATTER_RE.match(content)
    if not match:
        raise ValueError(f"Invalid or missing frontmatter in: {source_path}")

    yaml_str = match.group(1)
    body = content[match.end():]  # Everything after the closing ---

    if not body.strip():
        raise ValueError(f"SKILL.md body is empty: {source_path}")

    try:
        raw = yaml.safe_load(yaml_str)
    except yaml.YAMLError as e:
        raise ValueError(f"YAML parse error in {source_path}: {e}") from e

    if not isinstance(raw, dict):
        raise ValueError(f"Frontmatter must be a YAML mapping: {source_path}")

    if "name" not in raw:
        raise ValueError(f"Missing required 'name' field: {source_path}")
    if "description" not in raw:
        raise ValueError(f"Missing required 'description' field: {source_path}")

    name = str(raw["name"]).strip()
    if len(name) > MAX_NAME_LENGTH:
        raise ValueError(
            f"Skill name too long ({len(name)} > {MAX_NAME_LENGTH}): {source_path}"
        )

    desc = str(raw["description"]).strip()
    if len(desc) > MAX_DESCRIPTION_LENGTH:
        raise ValueError(
            f"Description too long ({len(desc)} > {MAX_DESCRIPTION_LENGTH}): {source_path}"
        )

    # Extract known fields, stuff everything else in extras
    known = {"name", "description", "version", "author", "tags", "priority", "requires"}
    extras = {k: v for k, v in raw.items() if k not in known}

    fm = SkillFrontmatter(
        name=name,
        description=desc,
        version=str(raw.get("version", "1.0.0")),
        author=str(raw.get("author", "")),
        tags=list(raw.get("tags", [])) if raw.get("tags") else [],
        priority=int(raw.get("priority", 0)),
        requires=list(raw.get("requires", [])) if raw.get("requires") else [],
        extras=extras,
    )

    return Skill(frontmatter=fm, body=body.strip(), source_path=source_path)


# ---- Validation ----

def validate_skill(skill: Skill) -> list[str]:
    """
    Run validation checks on a skill and return list of issues.
    Empty list = valid.
    """
    issues = []
    fm = skill.frontmatter

    # Name checks
    if not fm.name:
        issues.append("Name is empty")
    if not re.match(r'^[a-z0-9]([a-z0-9-]*[a-z0-9])?$', fm.name):
        issues.append(f"Name '{fm.name}' must be lowercase with hyphens only")

    # Description checks
    if len(fm.description) > MAX_DESCRIPTION_LENGTH:
        issues.append(f"Description too long ({len(fm.description)} chars)")

    if not fm.description.startswith("Use when"):
        issues.append(
            "Description should start with 'Use when' to describe trigger conditions"
        )

    # Body checks
    if not skill.body:
        issues.append("Body is empty")

    # Dependency checks
    for req in fm.requires:
        if not re.match(r'^[a-z0-9]([a-z0-9-]*[a-z0-9])?$', req):
            issues.append(f"Invalid dependency name format: '{req}'")

    return issues
