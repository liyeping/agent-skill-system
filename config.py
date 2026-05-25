"""
Configuration for Agent Skill System.

Override via environment variables with prefix SKILL_.
Example: SKILL_SKILLS_DIR=~/.agent/skills python examples/chat_demo.py
"""

import os
from pathlib import Path


# ---- Paths ----

# Where to find skill directories
SKILLS_DIR: str = os.environ.get(
    "SKILL_SKILLS_DIR",
    str(Path(__file__).parent / "skills"),
)

# Additional skill directories (comma-separated)
EXTRA_SKILLS_DIRS: list[str] = [
    d.strip()
    for d in os.environ.get("SKILL_EXTRA_DIRS", "").split(",")
    if d.strip()
]

# ---- Matching ----

# Minimum confidence score for a match (0-100)
MATCH_THRESHOLD: float = float(os.environ.get("SKILL_MATCH_THRESHOLD", "0.0"))

# Maximum number of skills to return from match_all
MAX_MATCHES: int = int(os.environ.get("SKILL_MAX_MATCHES", "3"))

# ---- Validation ----

# Strict mode: refuse to load skills that fail validation
STRICT_VALIDATION: bool = (
    os.environ.get("SKILL_STRICT_VALIDATION", "false").lower() == "true"
)

# Maximum skill file size in bytes (default: 100KB)
MAX_SKILL_SIZE: int = int(os.environ.get("SKILL_MAX_SIZE", "102400"))
