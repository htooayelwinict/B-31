"""
Git operation tools for version control in workspace.
"""

import subprocess
from pathlib import Path
from typing import Optional

# Workspace root for git operations
APP_ROOT = Path(__file__).parent.parent  # src/
WORKSPACE_ROOT = APP_ROOT / "var" / "workspace"


def _run_git(args: list[str], cwd: Optional[Path] = None) -> str:
    """Run a git command and return output."""
    work_dir = cwd or WORKSPACE_ROOT
    try:
        result = subprocess.run(
            ["git"] + args,
            cwd=work_dir,
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode != 0:
            return f"Git error: {result.stderr.strip()}"
        return result.stdout.strip() or "(no output)"
    except FileNotFoundError:
        return "Error: git not found in PATH"
    except subprocess.TimeoutExpired:
        return "Error: git command timed out"


def git_status() -> str:
    """Get git status of the workspace.
    
    Returns:
        Git status output
    """
    return _run_git(["status", "--short"])


def git_diff(path: Optional[str] = None) -> str:
    """Show git diff for workspace or specific file.
    
    Args:
        path: Optional file path to diff
        
    Returns:
        Diff output
    """
    args = ["diff"]
    if path:
        args.append(path)
    return _run_git(args)


def git_log(count: int = 5) -> str:
    """Show recent git commits.
    
    Args:
        count: Number of commits to show (default 5)
        
    Returns:
        Git log output
    """
    return _run_git(["log", f"-{count}", "--oneline"])


def git_init() -> str:
    """Initialize git repo in workspace if not exists.
    
    Returns:
        Confirmation message
    """
    git_dir = WORKSPACE_ROOT / ".git"
    if git_dir.exists():
        return "Git repo already initialized"
    
    WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)
    return _run_git(["init"])
