"""
Backend configuration for DeepAgents filesystem routing.

Uses CompositeBackend to route different paths to appropriate storage:
- /workspace/* -> FilesystemBackend (var/workspace/)
- /memories/*  -> StoreBackend (persistent)
- /           -> StateBackend (ephemeral)

AGENTS.md lives at .deepagents/AGENTS.md (project root), per DeepAgents convention.
"""

from pathlib import Path
from typing import Callable, Any

# App paths
APP_ROOT = Path(__file__).parent.parent
WORKSPACE_ROOT = APP_ROOT / "src" / "var" / "workspace"
DEEPAGENTS_DIR = APP_ROOT / ".deepagents"  # DeepAgents convention
MEMORIES_ROOT = DEEPAGENTS_DIR  # AGENTS.md lives here now


def ensure_directories():
    """Create necessary directories if they don't exist."""
    WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)
    DEEPAGENTS_DIR.mkdir(parents=True, exist_ok=True)


def create_composite_backend() -> Callable:
    """Create a CompositeBackend factory for the agent.
    
    Returns:
        Backend factory function for create_deep_agent
        
    Usage:
        from deepagents import create_deep_agent
        from src.backend import create_composite_backend
        
        agent = create_deep_agent(
            backend=create_composite_backend(),
            ...
        )
    """
    ensure_directories()
    
    # Lazy import to avoid dependency issues until deepagents is installed
    try:
        from deepagents.backends import (
            CompositeBackend, 
            StateBackend, 
            StoreBackend, 
            FilesystemBackend
        )
        
        def backend_factory(runtime):
            return CompositeBackend(
                default=StateBackend(runtime),  # Ephemeral scratch
                routes={
                    "/workspace/": FilesystemBackend(
                        root_dir=str(WORKSPACE_ROOT),
                        virtual_mode=False  # Real filesystem
                    ),
                    "/memories/": StoreBackend(runtime),  # Persistent
                }
            )
        
        return backend_factory
        
    except ImportError:
        # Fallback for when deepagents not installed yet
        def mock_backend_factory(runtime=None):
            return {
                "type": "mock",
                "workspace": str(WORKSPACE_ROOT),
                "memories": str(MEMORIES_ROOT),
            }
        
        return mock_backend_factory


# Convenience exports
__all__ = [
    "create_composite_backend",
    "WORKSPACE_ROOT",
    "DEEPAGENTS_DIR",
    "MEMORIES_ROOT",
    "ensure_directories",
]
