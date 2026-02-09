"""
Configuration loading for DeepAgents.
"""

import os
from pathlib import Path
from typing import Optional

# Try to load dotenv if available
try:
    from dotenv import load_dotenv
    HAVE_DOTENV = True
except ImportError:
    HAVE_DOTENV = False

# Load .env from project root
APP_ROOT = Path(__file__).parent.parent
ENV_PATH = APP_ROOT / ".env"

if HAVE_DOTENV and ENV_PATH.exists():
    load_dotenv(ENV_PATH)
elif ENV_PATH.exists():
    # Manual .env parsing fallback
    with open(ENV_PATH) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, _, value = line.partition('=')
                value = value.strip('"').strip("'")
                os.environ.setdefault(key.strip(), value)


def load_config() -> dict:
    """Load configuration from environment.
    
    Returns:
        Configuration dictionary
    """
    return {
        # API Keys
        "openrouter_api_key": os.getenv("OPENROUTER_API_KEY"),
        "openrouter_model": os.getenv("OPENROUTER_MODEL", "qwen/qwen3-coder-next"),
        
        # LangChain
        "langchain_tracing": os.getenv("LANGCHAIN_TRACING", "false").lower() == "true",
        "langchain_api_key": os.getenv("LANGCHAIN_API_KEY"),
        
        # App paths
        "app_root": str(APP_ROOT),
        "workspace_path": str(APP_ROOT / "var" / "workspace"),
        "memories_path": str(APP_ROOT / "var" / "memories"),
    }


def get_model() -> str:
    """Get the configured model string.
    
    Returns:
        Model identifier for LangChain/DeepAgents
    """
    config = load_config()
    return config.get("openrouter_model") or "claude-sonnet-4-5-20250929"


def get_api_key() -> Optional[str]:
    """Get the API key for model access.
    
    Returns:
        API key or None
    """
    return os.getenv("OPENROUTER_API_KEY") or os.getenv("ANTHROPIC_API_KEY")
