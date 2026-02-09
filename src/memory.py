"""
Memory system for persistent agent context.

Handles AGENTS.md files for cross-session context retention.

Per DeepAgents convention:
- Project AGENTS.md lives at <project_root>/.deepagents/AGENTS.md
- Global AGENTS.md lives at ~/.deepagents/<agent_name>/AGENTS.md
"""

from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).parent.parent  # B-31/
DEEPAGENTS_DIR = PROJECT_ROOT / ".deepagents"
AGENTS_MD_PATH = DEEPAGENTS_DIR / "AGENTS.md"

# Legacy path kept for migration
LEGACY_MEMORIES_ROOT = PROJECT_ROOT / "src" / "var" / "memories"


def load_agent_memory() -> str:
    """Load persistent agent memory from AGENTS.md.
    
    Checks .deepagents/AGENTS.md first (DeepAgents convention),
    falls back to legacy src/var/memories/AGENTS.md.
    
    Returns:
        Memory content or empty string if no memory file
    """
    if AGENTS_MD_PATH.exists():
        return AGENTS_MD_PATH.read_text(encoding="utf-8")
    # Fallback to legacy location
    legacy_path = LEGACY_MEMORIES_ROOT / "AGENTS.md"
    if legacy_path.exists():
        return legacy_path.read_text(encoding="utf-8")
    return ""


def save_agent_memory(content: str) -> None:
    """Save content to agent memory.
    
    Writes to .deepagents/AGENTS.md (DeepAgents convention).
    
    Args:
        content: Memory content to persist
    """
    DEEPAGENTS_DIR.mkdir(parents=True, exist_ok=True)
    AGENTS_MD_PATH.write_text(content, encoding="utf-8")


def append_to_memory(entry: str) -> None:
    """Append an entry to agent memory (.deepagents/AGENTS.md).
    
    Args:
        entry: New entry to add
    """
    current = load_agent_memory()
    updated = f"{current}\n\n{entry}" if current else entry
    save_agent_memory(updated)


def get_memory_paths() -> list[str]:
    """Get paths to all memory files.
    
    Returns:
        List of memory file paths for DeepAgents SDK
    """
    paths = []
    if AGENTS_MD_PATH.exists():
        paths.append(str(AGENTS_MD_PATH))
    # Also include legacy if still present
    legacy_path = LEGACY_MEMORIES_ROOT / "AGENTS.md"
    if legacy_path.exists() and str(legacy_path) != str(AGENTS_MD_PATH):
        paths.append(str(legacy_path))
    return paths


# Create initial AGENTS.md if it doesn't exist
def init_memory():
    """Initialize memory system with default AGENTS.md at .deepagents/."""
    DEEPAGENTS_DIR.mkdir(parents=True, exist_ok=True)
    if not AGENTS_MD_PATH.exists():
        default_content = """# Agent Memory

## Project Context
- Workspace: var/workspace/
- Role: Development contractor

## Preferences
- Write clean, documented code
- Use git for tracking changes
- Test before committing

## Learning Log
(Agent will append learnings here)
"""
        AGENTS_MD_PATH.write_text(default_content, encoding="utf-8")


__all__ = [
    "load_agent_memory",
    "save_agent_memory", 
    "append_to_memory",
    "get_memory_paths",
    "init_memory",
]
