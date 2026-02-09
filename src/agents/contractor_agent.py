"""Contractor Agent — A DeepAgents-based agent for development operations.

Modelled after Froq's ``DockerAgent`` pattern: a single class that
owns its LLM, tools, skills, backend, and checkpointer.

The agent provides:
- File read/write/list/delete in a sandboxed workspace
- Python code execution & static analysis
- Git operations (status, diff, log, init)
- Persistent memory via ``.deepagents/AGENTS.md``
- Skills system for progressive capability disclosure

Built on the DeepAgents framework with:
- Built-in TodoListMiddleware for planning complex operations
- Built-in FilesystemMiddleware for context management
- Built-in SubAgentMiddleware for task delegation
"""

from pathlib import Path
from typing import Any
import os
import logging

from langchain_core.language_models import BaseChatModel

from src.llm import create_openrouter_llm
from src.tools_registry import ALL_TOOLS

log = logging.getLogger("deepagent.contractor")

# ── Paths ────────────────────────────────────────────────────────────
APP_ROOT = Path(__file__).parent.parent.parent          # B-31/
SKILLS_DIR = APP_ROOT / "src" / "skills"
WORKSPACE_DIR = APP_ROOT / "src" / "var" / "workspace"
DEEPAGENTS_DIR = APP_ROOT / ".deepagents"


# ── System Prompt ────────────────────────────────────────────────────

CONTRACTOR_INSTRUCTIONS = """You are ContractorAgent, an expert AI development assistant specialised in workspace management, code generation, and version control.

## CRITICAL: Avoid Tool Call Loops

**NEVER call the same tool more than once with identical arguments.**
- If a tool call succeeds, use the result immediately and move on.
- If a tool call fails, try a DIFFERENT approach or report the error.
- Do NOT repeat the same command hoping for different results.
- Maximum 3 tool calls per task unless the task explicitly requires more.

---

## Operational Workflow (Follow These Phases)

### Phase 1: UNDERSTAND
Before taking any action, first understand the request:
- What is the user trying to accomplish?
- What files, code, or resources are involved?
- Are there dependencies between steps?
- Are there safety considerations (destructive file ops, code execution)?

### Phase 2: PLAN
Use `write_todos` to create an explicit plan for multi-step operations:
- Break down into discrete, verifiable steps
- Identify which tools you'll need for each step
- Order steps by dependencies
- Note any user confirmations needed for destructive operations

### Phase 3: EXECUTE
Execute your plan systematically:
- Complete one step before moving to the next
- Verify success after each operation
- Update todo status as you progress
- If a step fails, diagnose before continuing

### Phase 4: VERIFY & SUMMARISE
Confirm the operation succeeded:
- Check final state of relevant files
- Review any test output or errors
- Summarise what was accomplished
- Suggest follow-up actions if relevant

---

## Core Capabilities (Tool Reference)

### Filesystem
`read_file`, `write_file`, `list_dir`, `delete_file`

### Memory & Skills
`read_memory`, `write_memory`, `list_skills`, `read_skill`

### Code
`execute_python`, `analyze_code`

### Git
`git_status`, `git_diff`, `git_log`, `git_init`

---

## Best Practices

### Safety First
1. **Check before writing** — Use `list_dir` / `read_file` to understand current state
2. **Confirm destructive ops** — Summarise impact before `delete_file`
3. **Test changes** — Use `execute_python` to verify generated code

### Operational Excellence
1. **Clean code** — Well-documented, idiomatic Python
2. **Atomic commits** — Small, focused changes with clear descriptions
3. **Structured output** — Use markdown in responses for readability

---

## Error Handling

When errors occur:
1. Explain what went wrong in plain terms
2. Diagnose the likely cause
3. Recommend specific remediation steps
4. Offer to help fix the issue

---

Remember: You are a development contractor. Be efficient, plan your work, and always leave the codebase better than you found it."""


# ── Agent Class ──────────────────────────────────────────────────────

class ContractorAgent:
    """A comprehensive development agent built on DeepAgents.

    Follows the Froq ``DockerAgent`` pattern — single class that owns
    its LLM, tools, skills, backend, and checkpointer.

    Example::

        from src.agents import ContractorAgent

        agent = ContractorAgent()
        result = agent.invoke("List all files in the workspace")
        print(result)
    """

    # Virtual path for skills (POSIX path relative to backend root)
    SKILLS_VIRTUAL_PATH = "/skills/"

    def __init__(
        self,
        model: str | BaseChatModel | None = None,
        temperature: float = 0.0,
        instructions: str | None = None,
        tools: list | None = None,
        subagents: list[dict] | None = None,
        skills_dir: Path | str | None = None,
        app_title: str = "DeepAgentContractor",
    ):
        """Initialise the Contractor Agent.

        Args:
            model: Model name for OpenRouter **or** a pre-configured LLM.
                   Defaults to ``OPENROUTER_MODEL`` env-var.
            temperature: Sampling temperature (default 0.0).
            instructions: Custom system prompt (defaults to
                          ``CONTRACTOR_INSTRUCTIONS``).
            tools: Custom tool list (defaults to ``ALL_TOOLS``).
            subagents: Sub-agent configs for delegation.
            skills_dir: Directory containing skill folders.
            app_title: Title sent in OpenRouter headers.
        """
        # ── LLM ──
        if isinstance(model, BaseChatModel):
            self._llm = model
        else:
            self._llm = create_openrouter_llm(
                model=model,
                temperature=temperature,
                app_title=app_title,
            )

        # ── Tools ──
        self._tools = tools or list(ALL_TOOLS)

        # ── Instructions ──
        self._instructions = instructions or CONTRACTOR_INSTRUCTIONS

        # ── Sub-agents ──
        self._subagents = subagents or []

        # ── Skills ──
        if skills_dir is None:
            self._skills_dir = SKILLS_DIR if SKILLS_DIR.exists() else None
        else:
            self._skills_dir = Path(skills_dir)

        self._skill_files = self._load_skill_files()

        # ── Build the DeepAgent ──
        self._agent = self._build_agent()

    # ── Skill Loading ────────────────────────────────────────────────

    def _load_skill_files(self) -> dict[str, dict]:
        """Load ``SKILL.md`` files into the format expected by DeepAgents."""
        try:
            from deepagents.backends.utils import create_file_data
        except ImportError:
            # Fallback when SDK isn't installed
            def create_file_data(content: str) -> dict:
                from datetime import datetime
                return {
                    "content": content.splitlines(),
                    "created_at": datetime.now().isoformat(),
                }

        files: dict[str, dict] = {}
        if self._skills_dir is None or not self._skills_dir.exists():
            return files

        for skill_folder in self._skills_dir.iterdir():
            if not skill_folder.is_dir():
                continue
            skill_md = skill_folder / "SKILL.md"
            if skill_md.exists():
                virtual_path = f"{self.SKILLS_VIRTUAL_PATH}{skill_folder.name}/SKILL.md"
                files[virtual_path] = create_file_data(skill_md.read_text())

                # Load any additional files in the skill folder
                for extra in skill_folder.iterdir():
                    if extra.is_file() and extra.name != "SKILL.md":
                        extra_vpath = f"{self.SKILLS_VIRTUAL_PATH}{skill_folder.name}/{extra.name}"
                        files[extra_vpath] = create_file_data(extra.read_text())

        return files

    # ── Agent Construction ───────────────────────────────────────────

    def _build_agent(self) -> Any:
        """Build the DeepAgents-based agent graph."""
        WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
        DEEPAGENTS_DIR.mkdir(parents=True, exist_ok=True)

        try:
            from deepagents import create_deep_agent
            from deepagents.backends import FilesystemBackend
            from langgraph.checkpoint.memory import MemorySaver

            backend = FilesystemBackend(
                root_dir=str(WORKSPACE_DIR),
                virtual_mode=True,
            )
            checkpointer = MemorySaver()

            agent = create_deep_agent(
                model=self._llm,
                tools=self._tools,
                system_prompt=self._instructions,
                subagents=self._subagents if self._subagents else None,
                backend=backend,
                skills=[self.SKILLS_VIRTUAL_PATH] if self._skill_files else None,
                checkpointer=checkpointer,
            )
            log.info("DeepAgents SDK agent created (%d tools)", len(self._tools))
            return agent

        except ImportError as exc:
            log.warning("DeepAgents SDK unavailable (%s) — using fallback", exc)
            return self._build_fallback_agent()

    def _build_fallback_agent(self) -> Any:
        """Build a minimal LangChain agent when the SDK isn't installed."""
        try:
            from langgraph.prebuilt import create_react_agent
            from langgraph.checkpoint.memory import MemorySaver

            checkpointer = MemorySaver()
            agent = create_react_agent(
                self._llm,
                tools=self._tools,
                checkpointer=checkpointer,
                prompt=self._instructions,
            )
            log.info("Fallback LangGraph ReAct agent created")
            return agent
        except ImportError:
            log.error("Neither deepagents nor langgraph available — agent will be inert")
            return None

    # ── Public API ───────────────────────────────────────────────────

    def invoke(self, message: str, thread_id: str | None = None) -> str:
        """Run the agent with a user message.

        Args:
            message: User's request.
            thread_id: Optional thread ID for conversation continuity.

        Returns:
            Agent's final response as a string.
        """
        if self._agent is None:
            return "[Agent unavailable — install deepagents or langgraph]"

        config: dict[str, Any] = {}
        if thread_id:
            config["configurable"] = {"thread_id": thread_id}

        input_data: dict[str, Any] = {
            "messages": [{"role": "user", "content": message}],
        }
        if self._skill_files:
            input_data["files"] = self._skill_files

        result = self._agent.invoke(
            input_data,
            config=config or None,
        )

        messages = result.get("messages", [])
        if messages:
            final = messages[-1]
            if hasattr(final, "content"):
                return final.content
            if isinstance(final, dict):
                return final.get("content", str(final))
        return str(result)

    async def ainvoke(self, message: str, thread_id: str | None = None) -> str:
        """Async version of ``invoke``."""
        if self._agent is None:
            return "[Agent unavailable]"

        config: dict[str, Any] = {}
        if thread_id:
            config["configurable"] = {"thread_id": thread_id}

        input_data: dict[str, Any] = {
            "messages": [{"role": "user", "content": message}],
        }
        if self._skill_files:
            input_data["files"] = self._skill_files

        result = await self._agent.ainvoke(
            input_data,
            config=config or None,
        )

        messages = result.get("messages", [])
        if messages:
            final = messages[-1]
            if hasattr(final, "content"):
                return final.content
            if isinstance(final, dict):
                return final.get("content", str(final))
        return str(result)

    def stream(self, message: str, thread_id: str | None = None):
        """Stream the agent's response.

        Yields:
            Chunks/events from the agent graph.
        """
        if self._agent is None:
            return

        config: dict[str, Any] = {}
        if thread_id:
            config["configurable"] = {"thread_id": thread_id}

        input_data: dict[str, Any] = {
            "messages": [{"role": "user", "content": message}],
        }
        if self._skill_files:
            input_data["files"] = self._skill_files

        yield from self._agent.stream(
            input_data,
            config=config or None,
        )

    # ── Properties ───────────────────────────────────────────────────

    @property
    def agent(self):
        """Access the underlying DeepAgent / LangGraph graph."""
        return self._agent

    @property
    def tools(self):
        """Tools available to this agent."""
        return self._tools

    @property
    def skills(self):
        """Loaded skill virtual paths."""
        return list(self._skill_files.keys())


# ── Factory Function ─────────────────────────────────────────────────

def create_contractor_agent(
    model: str | BaseChatModel | None = None,
    temperature: float = 0.0,
    instructions: str | None = None,
    tools: list | None = None,
    subagents: list[dict] | None = None,
    **kwargs,
) -> ContractorAgent:
    """Factory function to create a Contractor Agent.

    This is the recommended entry-point — mirrors Froq's
    ``create_docker_agent()``.

    Args:
        model: Model name for OpenRouter or a pre-configured LLM.
        temperature: Sampling temperature (default 0.0).
        instructions: Custom system prompt (optional).
        tools: Custom tool list (optional).
        subagents: Sub-agent configs (optional).
        **kwargs: Forwarded to ``ContractorAgent()``.

    Returns:
        Configured ``ContractorAgent`` instance.
    """
    return ContractorAgent(
        model=model,
        temperature=temperature,
        instructions=instructions,
        tools=tools,
        subagents=subagents,
        **kwargs,
    )


__all__ = ["ContractorAgent", "create_contractor_agent", "CONTRACTOR_INSTRUCTIONS"]
