"""
DeepAgents — Multi-agent system with planning and subagent coordination.

Built on LangChain/LangGraph for advanced AI agent orchestration.
Follows the Froq pattern: clean factories, proper agent classes, themed CLI.

Key conventions (from DeepAgents Reference):
- Project AGENTS.md lives at .deepagents/AGENTS.md
- Workspace files at src/var/workspace/
- Skills at src/skills/<name>/SKILL.md
"""

__version__ = "0.1.0"

from src.llm import create_openrouter_llm, get_config
from src.backend import create_composite_backend
from src.config import load_config
from src.memory import load_agent_memory, init_memory, DEEPAGENTS_DIR, AGENTS_MD_PATH

__all__ = [
    "create_openrouter_llm",
    "get_config",
    "create_composite_backend",
    "load_config",
    "load_agent_memory",
    "init_memory",
    "DEEPAGENTS_DIR",
    "AGENTS_MD_PATH",
]
