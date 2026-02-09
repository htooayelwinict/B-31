"""
Filesystem tools for agent workspace operations.

All file operations are scoped to the app's var/ directory.
Special read-only access to memories/ and skills/ directories.

Memory (AGENTS.md) lives at .deepagents/ per DeepAgents convention.
"""

import os
from pathlib import Path
from typing import Optional

# App workspace root - all agent file operations happen here
APP_ROOT = Path(__file__).parent.parent  # src/
PROJECT_ROOT = APP_ROOT.parent           # B-31/
WORKSPACE_ROOT = APP_ROOT / "var" / "workspace"
DEEPAGENTS_DIR = PROJECT_ROOT / ".deepagents"  # AGENTS.md lives here
SKILLS_ROOT = APP_ROOT / "skills"

# Legacy path for backward compat
LEGACY_MEMORIES_ROOT = APP_ROOT / "var" / "memories"

# Read-only directories agent can access
READONLY_ROOTS = [DEEPAGENTS_DIR, LEGACY_MEMORIES_ROOT, SKILLS_ROOT]


def _ensure_workspace():
    """Ensure workspace directories exist."""
    WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)
    DEEPAGENTS_DIR.mkdir(parents=True, exist_ok=True)


def _resolve_path(path: str, allow_readonly: bool = False) -> Path:
    """Resolve path within workspace, preventing escape.
    
    Args:
        path: Relative path 
        allow_readonly: If True, also check readonly directories (memories, skills)
    """
    _ensure_workspace()
    clean_path = path.lstrip("/")
    
    # Check workspace first
    resolved = (WORKSPACE_ROOT / clean_path).resolve()
    if str(resolved).startswith(str(WORKSPACE_ROOT.resolve())):
        return resolved
    
    # Check readonly directories if allowed
    if allow_readonly:
        for root in READONLY_ROOTS:
            if root.exists():
                resolved = (root / clean_path).resolve()
                if str(resolved).startswith(str(root.resolve())):
                    return resolved
    
    raise ValueError(f"Path not accessible: {path}")


def read_file(path: str) -> str:
    """Read a file from the workspace.
    
    Args:
        path: Relative path within workspace (e.g., "project/main.py")
        
    Returns:
        File contents as string
    """
    file_path = _resolve_path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return file_path.read_text(encoding="utf-8")


def write_file(path: str, content: str) -> str:
    """Write content to a file in the workspace.
    
    Args:
        path: Relative path within workspace
        content: Content to write
        
    Returns:
        Confirmation message
    """
    file_path = _resolve_path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")
    return f"Written {len(content)} bytes to {path}"


def list_dir(path: str = "") -> str:
    """List directory contents in the workspace.
    
    Args:
        path: Relative path within workspace (empty = root)
        
    Returns:
        Directory listing
    """
    dir_path = _resolve_path(path) if path else WORKSPACE_ROOT
    if not dir_path.exists():
        raise FileNotFoundError(f"Directory not found: {path}")
    if not dir_path.is_dir():
        raise NotADirectoryError(f"Not a directory: {path}")
    
    items = []
    for item in sorted(dir_path.iterdir()):
        prefix = "[DIR] " if item.is_dir() else "[FILE]"
        items.append(f"{prefix} {item.name}")
    
    return "\n".join(items) if items else "(empty directory)"


def delete_file(path: str) -> str:
    """Delete a file from the workspace.
    
    Args:
        path: Relative path within workspace
        
    Returns:
        Confirmation message
    """
    file_path = _resolve_path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    if file_path.is_dir():
        raise IsADirectoryError(f"Cannot delete directory with this tool: {path}")
    
    file_path.unlink()
    return f"Deleted: {path}"


def read_memory(filename: str = "AGENTS.md") -> str:
    """Read from persistent memory (.deepagents/ directory).
    
    Args:
        filename: Memory file to read (default: AGENTS.md)
        
    Returns:
        Memory file contents
    """
    _ensure_workspace()
    mem_file = DEEPAGENTS_DIR / filename
    if not mem_file.exists():
        # Fallback to legacy location
        legacy = LEGACY_MEMORIES_ROOT / filename
        if legacy.exists():
            return legacy.read_text(encoding="utf-8")
        return "(no memory found)"
    return mem_file.read_text(encoding="utf-8")


def write_memory(content: str, filename: str = "AGENTS.md") -> str:
    """Write to persistent memory (.deepagents/ directory).
    
    Args:
        content: Content to write
        filename: Memory file to write (default: AGENTS.md)
        
    Returns:
        Confirmation message
    """
    _ensure_workspace()
    mem_file = DEEPAGENTS_DIR / filename
    mem_file.write_text(content, encoding="utf-8")
    return f"Memory saved to .deepagents/{filename}"


def list_skills() -> str:
    """List available skill directories.
    
    Returns:
        List of available skills
    """
    if not SKILLS_ROOT.exists():
        return "(no skills found)"
    
    skills = []
    for skill_dir in sorted(SKILLS_ROOT.iterdir()):
        if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists():
            skills.append(f"- {skill_dir.name}")
    
    return "\n".join(skills) if skills else "(no skills found)"


def read_skill(skill_name: str) -> str:
    """Read a skill's SKILL.md file.
    
    Args:
        skill_name: Name of the skill directory
        
    Returns:
        Skill definition contents
    """
    if not SKILLS_ROOT.exists():
        raise FileNotFoundError("Skills directory not found")
    
    skill_file = SKILLS_ROOT / skill_name / "SKILL.md"
    if not skill_file.exists():
        raise FileNotFoundError(f"Skill not found: {skill_name}")
    
    return skill_file.read_text(encoding="utf-8")
