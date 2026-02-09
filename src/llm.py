"""
LLM Provider — clean OpenRouter access via LangChain ChatOpenAI.

Follows the Froq pattern: a single factory function that returns a
ready-to-use LangChain ``BaseChatModel`` configured for OpenRouter.

Configuration comes from environment / ``.env``:
    OPENROUTER_API_KEY  — API key for OpenRouter
    OPENROUTER_MODEL    — Model to use (default: qwen/qwen3-coder-next)
    OPENROUTER_BASE_URL — Custom base URL (default: https://openrouter.ai/api/v1)
"""

import os
from pathlib import Path
from typing import Optional

# Load .env (graceful — dotenv is optional)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


# ── Configuration ───────────────────────────────────────────────────

DEFAULT_MODEL = "qwen/qwen3-coder-next"
DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_APP_NAME = "DeepAgent Contractor"
DEFAULT_APP_URL = "https://github.com/deepagents"


def get_config() -> dict[str, str]:
    """Return LLM configuration from environment."""
    return {
        "api_key": os.getenv("OPENROUTER_API_KEY", ""),
        "model": os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL),
        "base_url": os.getenv("OPENROUTER_BASE_URL", DEFAULT_BASE_URL),
        "app_name": os.getenv("APP_NAME", DEFAULT_APP_NAME),
        "app_url": os.getenv("APP_URL", DEFAULT_APP_URL),
    }


# ── Factory ─────────────────────────────────────────────────────────

def create_openrouter_llm(
    model: Optional[str] = None,
    temperature: float = 0.0,
    app_title: Optional[str] = None,
):
    """Create a LangChain ChatOpenAI configured for OpenRouter.

    This is the **primary** way to get an LLM instance.  It mirrors
    Froq's ``create_openrouter_llm()`` so the two projects share the
    same clean pattern.

    Args:
        model: OpenRouter model identifier.  Falls back to
               ``OPENROUTER_MODEL`` env-var, then ``DEFAULT_MODEL``.
        temperature: Sampling temperature (default 0.0 for deterministic).
        app_title: Application title sent in OpenRouter headers.

    Returns:
        ``ChatOpenAI`` instance ready for LangChain / DeepAgents.

    Raises:
        ImportError: When ``langchain-openai`` is not installed.
        ValueError: When ``OPENROUTER_API_KEY`` is empty.
    """
    from langchain_openai import ChatOpenAI

    config = get_config()

    api_key = config["api_key"]
    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY is not set. "
            "Add it to your .env file or export it."
        )

    return ChatOpenAI(
        model=model or config["model"],
        openai_api_key=api_key,
        openai_api_base=config["base_url"],
        temperature=temperature,
        default_headers={
            "HTTP-Referer": config["app_url"],
            "X-Title": app_title or config["app_name"],
        },
    )


__all__ = ["create_openrouter_llm", "get_config"]
