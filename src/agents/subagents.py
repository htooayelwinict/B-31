"""
Subagent definitions for specialised task handling.

Uses tools_registry.py for tools and llm.py for model creation.
Following Froq / DeepAgents SDK patterns.
"""

from typing import List
from pathlib import Path

from src.tools_registry import ALL_TOOLS
from src.agents.prompts import SUBAGENT_SYSTEM_PROMPTS

# Paths for skill loading
SKILLS_DIR = Path(__file__).parent.parent / "skills"


def load_skill_context() -> str:
    """Load all SKILL.md files as context for the agent."""
    skills = []
    if SKILLS_DIR.exists():
        for skill_dir in SKILLS_DIR.iterdir():
            if skill_dir.is_dir():
                skill_md = skill_dir / "SKILL.md"
                if skill_md.exists():
                    content = skill_md.read_text(encoding="utf-8")
                    skills.append(f"### {skill_dir.name}\n{content}")
    return "\n\n".join(skills) if skills else ""


def get_contractor_model():
    """Get ChatOpenAI model for the contractor via ``create_openrouter_llm``."""
    from src.llm import create_openrouter_llm
    return create_openrouter_llm()


# =============================================================================
# CONTRACTOR AGENT — Definition
# =============================================================================

CONTRACTOR_SYSTEM_PROMPT = SUBAGENT_SYSTEM_PROMPTS["contractor-agent"]

CONTRACTOR_AGENT = {
    "name": "contractor-agent",
    "description": (
        "Development contractor that manages workspace files, "
        "runs code, and tracks changes with git"
    ),
    "system_prompt": CONTRACTOR_SYSTEM_PROMPT,
    "tools": ALL_TOOLS,
}


def get_subagent_config(include_model: bool = False) -> dict:
    """Get subagent config for DeepAgents SDK."""
    config = {
        "name": CONTRACTOR_AGENT["name"],
        "description": CONTRACTOR_AGENT["description"],
        "system_prompt": CONTRACTOR_AGENT["system_prompt"],
        "tools": CONTRACTOR_AGENT["tools"],
    }
    if include_model:
        config["model"] = get_contractor_model()
    return config


# Default subagent registry
DEFAULT_SUBAGENTS: List[dict] = [
    {
        "name": CONTRACTOR_AGENT["name"],
        "description": CONTRACTOR_AGENT["description"],
        "system_prompt": CONTRACTOR_AGENT["system_prompt"],
        "tools": CONTRACTOR_AGENT["tools"],
    },
]
