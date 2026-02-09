"""
Orchestrator for DeepAgents Contractor Agent.

Thin delegation layer — the real work lives in ``ContractorAgent``
(following the Froq pattern where ``DockerAgent`` owns everything).

This module exists so legacy call-sites that import ``create_agent``
continue to work.
"""

import logging
from pathlib import Path

log = logging.getLogger("deepagent.orchestrator")

# Paths (aligned with DeepAgents convention)
APP_ROOT = Path(__file__).parent.parent.parent
SKILLS_DIR = APP_ROOT / "src" / "skills"
DEEPAGENTS_DIR = APP_ROOT / ".deepagents"


def get_skill_paths() -> list[str]:
    """Get paths to all skill directories."""
    skills = []
    if SKILLS_DIR.exists():
        for skill_dir in SKILLS_DIR.iterdir():
            if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists():
                skills.append(str(skill_dir))
    return skills


def get_memory_paths() -> list[str]:
    """Get paths to AGENTS.md files."""
    from src.memory import get_memory_paths as _get_mem_paths
    return _get_mem_paths()


def create_agent(use_subagents: bool = True):
    """Create the Contractor Agent.

    Delegates entirely to ``ContractorAgent`` — kept for backward
    compatibility with ``cli.py`` and tests.

    Returns:
        ``ContractorAgent`` instance.
    """
    from src.agents.contractor_agent import ContractorAgent
    from src.agents.subagents import DEFAULT_SUBAGENTS

    subagents = DEFAULT_SUBAGENTS if use_subagents else None

    log.info(
        "Creating ContractorAgent | skills=%s | memory=%s",
        get_skill_paths(),
        get_memory_paths(),
    )

    return ContractorAgent(subagents=subagents)


__all__ = ["create_agent"]
