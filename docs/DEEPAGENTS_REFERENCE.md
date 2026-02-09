# DeepAgents Reference Documentation

> LangChain DeepAgents - Comprehensive reference for building production-ready AI agents

**Sources:**
- [Official Docs](https://docs.langchain.com/oss/python/deepagents/overview)
- [GitHub Repo](https://github.com/langchain-ai/deepagents)
- [DataCamp Tutorial](https://www.datacamp.com/tutorial/deep-agents)
- [LangChain Academy](https://academy.langchain.com/)

---

## 1. Overview

### What is DeepAgents?

**DeepAgents** is an agent harness built on LangChain and LangGraph. It provides a ready-to-run agent with built-in capabilities:

- **Planning** - Task breakdown via `write_todos` / `read_todos`
- **Filesystem** - `read_file`, `write_file`, `edit_file`, `ls`, `glob`, `grep`
- **Shell access** - `execute` for running commands (with sandboxing)
- **Sub-agents** - `task` for delegating work with isolated context
- **Context management** - Auto-summarization, large outputs saved to files
- **Memory** - Persistent storage across conversations

### Key Characteristics

| Feature | Description |
|---------|-------------|
| **Planning** | Break down complex tasks into subtasks, adapt plans dynamically |
| **Context Management** | Retain info across long conversations, multiple steps |
| **Sub-agent Delegation** | Spawn specialized agents for focused tasks |
| **File System Integration** | Virtual FS for persistent memory and workspace sharing |
| **Detailed System Prompts** | Comprehensive workflows with few-shot examples |

### When to Use DeepAgents

**Use DeepAgents SDK when building agents that:**
- Handle complex, multi-step tasks requiring planning
- Manage large amounts of context via filesystem
- Delegate work to specialized subagents
- Persist memory across conversations/threads

**Use DeepAgents CLI when you want:**
- Interactive terminal-based coding assistant
- Custom skills and persistent memory
- Remote sandboxes (Modal, Runloop, Daytona)
- Human-in-the-loop approval controls

**For simpler agents**, consider LangChain's `create_agent` or custom LangGraph workflows.

---

## 2. Installation

```bash
# Python package
pip install deepagents

# Or with uv
uv add deepagents

# CLI tool
uv tool install deepagents-cli
```

### API Keys Required

```bash
# Model provider (choose one)
export ANTHROPIC_API_KEY="your-key"  # Claude
export OPENAI_API_KEY="your-key"     # OpenAI
export GOOGLE_API_KEY="your-key"     # Gemini

# Optional: Web search
export TAVILY_API_KEY="your-key"

# Optional: LangSmith tracing
export LANGCHAIN_TRACING=true
export LANGCHAIN_API_KEY="your-key"
export DEEPAGENTS_LANGSMITH_PROJECT="my-deep-agent-execution"
```

### Provider Priority (CLI)

| Priority | API Key | Default Model |
|----------|---------|---------------|
| 1st | `OPENAI_API_KEY` | `gpt-5.2` |
| 2nd | `ANTHROPIC_API_KEY` | `claude-sonnet-4-5-20250929` |
| 3rd | `GOOGLE_API_KEY` | `gemini-3-pro-preview` |

---

## 3. Quickstart

### Basic Agent

```python
from deepagents import create_deep_agent

agent = create_deep_agent()
result = agent.invoke({
    "messages": [{"role": "user", "content": "Research LangGraph and write a summary"}]
})
print(result["messages"][-1].content)
```

### Agent with Custom Tools

```python
import os
from typing import Literal
from tavily import TavilyClient
from deepagents import create_deep_agent

# Create search tool
tavily_client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])

def internet_search(
    query: str,
    max_results: int = 5,
    topic: Literal["general", "news", "finance"] = "general",
    include_raw_content: bool = False,
):
    """Run a web search"""
    return tavily_client.search(
        query,
        max_results=max_results,
        include_raw_content=include_raw_content,
        topic=topic,
    )

# Create agent with tool and system prompt
research_instructions = """
You are an expert researcher. Conduct thorough research and write polished reports.
Use the internet_search tool for gathering information.
"""

agent = create_deep_agent(
    tools=[internet_search],
    system_prompt=research_instructions
)

result = agent.invoke({
    "messages": [{"role": "user", "content": "What is LangGraph?"}]
})
```

---

## 4. API Reference

### `create_deep_agent()`

**Signature:**
```python
def create_deep_agent(
    name: str | None = None,
    model: str | BaseChatModel | None = None,
    tools: Sequence[BaseTool | Callable | dict[str, Any]] | None = None,
    *,
    system_prompt: str | SystemMessage | None = None,
    middleware: Sequence[Any] | None = None,
    subagents: Sequence[dict | CompiledSubAgent] | None = None,
    backend: Callable | None = None,
    store: BaseStore | None = None,
    skills: Sequence[str] | None = None,
    memory: Sequence[str] | None = None,
    interrupt_on: dict[str, bool | dict] | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph
```

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `name` | `str \| None` | `None` | Agent name for logging |
| `model` | `str \| BaseChatModel` | `claude-sonnet-4-5-20250929` | LLM to use |
| `tools` | `Sequence[Tool]` | `[]` | Custom tools to add |
| `system_prompt` | `str \| SystemMessage` | Default built-in | Custom instructions |
| `middleware` | `Sequence[Middleware]` | Default 3 | Custom middleware stack |
| `subagents` | `Sequence[dict]` | `[]` | Specialized subagents |
| `backend` | `Callable` | `StateBackend` | Virtual filesystem |
| `store` | `BaseStore` | `None` | LangGraph Store for persistence |
| `skills` | `Sequence[str]` | `[]` | Paths to skill directories |
| `memory` | `Sequence[str]` | `[]` | AGENTS.md file paths |
| `interrupt_on` | `dict[str, bool \| dict]` | `{}` | Human-in-the-loop config |
| `checkpointer` | `BaseCheckpointSaver` | `None` | For persistence/interrupts |

**Returns:** `CompiledStateGraph` - A LangGraph graph (use with streaming, Studio, checkpointers)

---

## 5. Customization

### Model Selection

```python
from langchain.chat_models import init_chat_model
from deepagents import create_deep_agent

# String format (auto-detects provider)
agent = create_deep_agent(model="gpt-4o")
agent = create_deep_agent(model="claude-opus-4-5-20251101")

# Or use LangChain init_chat_model
llm = init_chat_model("openai:gpt-4o")
agent = create_deep_agent(model=llm)
```

### Custom Tools

```python
from langchain.tools import tool

@tool
def get_weather(city: str) -> str:
    """Get the weather in a city."""
    return f"The weather in {city} is sunny."

agent = create_deep_agent(tools=[get_weather])
```

### System Prompt

```python
research_instructions = """
You are an expert researcher. Your job is to conduct thorough research
and then write a polished report.

Always:
1. Create a plan before starting
2. Use multiple sources
3. Synthesize findings into clear conclusions
"""

agent = create_deep_agent(system_prompt=research_instructions)
```

### Subagents

```python
subagents = [
    {
        "name": "research-agent",
        "description": "Conducts deep research on specific topics",
        "system_prompt": "You are a research specialist. Focus intensively...",
        "tools": [internet_search],
        "model": "openai:gpt-4.1",  # Optional override
    },
    {
        "name": "analysis-agent",
        "description": "Analyzes data and draws insights",
        "system_prompt": "You are a data analyst. Examine the provided information...",
        "tools": [read_file, write_file],
    }
]

agent = create_deep_agent(subagents=subagents)
```

### Middleware

```python
from langchain.agents.middleware import wrap_tool_call

call_count = [0]

@wrap_tool_call
def log_tool_calls(request, handler):
    """Intercept and log every tool call"""
    call_count[0] += 1
    tool_name = request.name if hasattr(request, 'name') else str(request)
    print(f"[Middleware] Tool call #{call_count[0]}: {tool_name}")
    result = handler(request)
    print(f"[Middleware] Completed")
    return result

agent = create_deep_agent(
    tools=[get_weather],
    middleware=[log_tool_calls],
)
```

---

## 6. Backends (Virtual Filesystems)

### StateBackend (Default)

```python
from deepagents.backends import StateBackend

# Ephemeral, single-thread only
agent = create_deep_agent()  # Uses StateBackend by default
```

### FilesystemBackend

```python
from deepagents.backends import FilesystemBackend

# Local machine filesystem
agent = create_deep_agent(
    backend=FilesystemBackend(root_dir=".", virtual_mode=True)
)
```

### StoreBackend (Cross-Thread Persistence)

```python
from langgraph.store.memory import InMemoryStore
from deepagents.backends import StoreBackend

store = InMemoryStore()
agent = create_deep_agent(
    backend=(lambda rt: StoreBackend(rt)),
    store=store
)
```

### CompositeBackend (Mixed Storage)

```python
from deepagents.backends import CompositeBackend, StateBackend, StoreBackend

composite_backend = lambda rt: CompositeBackend(
    default=StateBackend(rt),  # Ephemeral by default
    routes={
        "/memories/": StoreBackend(rt),  # Persistent for memories
    }
)

agent = create_deep_agent(
    backend=composite_backend,
    store=InMemoryStore()
)
```

---

## 7. Human-in-the-Loop

```python
from langgraph.checkpoint.memory import MemorySaver
from deepagents import create_deep_agent

# Checkpointer REQUIRED for human-in-the-loop
checkpointer = MemorySaver()

agent = create_deep_agent(
    model="claude-sonnet-4-5-20250929",
    tools=[delete_file, read_file, send_email],
    interrupt_on={
        "delete_file": True,  # approve, edit, reject
        "read_file": False,   # No interrupt
        "send_email": {"allowed_decisions": ["approve", "reject"]},  # No edit
    },
    checkpointer=checkpointer
)

# Use with thread_id for persistence
result = agent.invoke(
    {"messages": [{"role": "user", "content": "..."}]},
    config={"configurable": {"thread_id": "12345"}}
)
```

---

## 8. Skills System

### Skill Structure

```
skills/
└── my-skill/
    └── SKILL.md
    ├── scripts/      # Optional
    └── resources/    # Optional
```

### Adding Skills (SDK)

```python
from urllib.request import urlopen

skill_url = "https://raw.githubusercontent.com/.../SKILL.md"
with urlopen(skill_url) as response:
    skill_content = response.read().decode('utf-8')

agent = create_deep_agent(
    skills=["./skills/"],
    checkpointer=MemorySaver()
)

result = agent.invoke(
    {
        "messages": [{"role": "user", "content": "What is langgraph?"}],
        "files": {"/skills/my-skill/SKILL.md": skill_content}
    },
    config={"configurable": {"thread_id": "12345"}}
)
```

### Managing Skills (CLI)

```bash
# Create skill
deepagents skills create my-skill

# Create project skill
deepagents skills create my-skill --project

# List skills
deepagents skills list
deepagents skills list --project

# Get skill info
deepagents skills info my-skill
```

---

## 9. Memory System

### AGENTS.md Files

**Global AGENTS.md** (`~/.deepagents/<agent_name>/AGENTS.md`):
- Your personality, style, universal coding preferences
- General tone and communication style
- Universal coding preferences (formatting, type hints)
- Tool usage patterns that apply everywhere

**Project AGENTS.md** (`.deepagents/AGENTS.md` in project root):
- Project-specific context and conventions
- Project architecture and design patterns
- Coding conventions specific to codebase
- Testing strategies and deployment processes

### Using Memory (SDK)

```python
from deepagents.backends.utils import create_file_data
from langgraph.checkpoint.memory import MemorySaver

# Load AGENTS.md content
with open("AGENTS.md", "r") as f:
    agents_md = f.read()

checkpointer = MemorySaver()

agent = create_deep_agent(
    memory=["/AGENTS.md"],
    checkpointer=checkpointer
)

result = agent.invoke(
    {
        "messages": [{"role": "user", "content": "What's in your memory?"}],
        "files": {"/AGENTS.md": create_file_data(agents_md)}
    },
    config={"configurable": {"thread_id": "123456"}}
)
```

### CLI Memory Storage

```
~/.deepagents/<agent_name>/memories/
├── api-conventions.md
├── database-schema.md
└── deployment-process.md
```

**Memory-first protocol:**
1. **Research** - Searches memory before tasks
2. **Response** - Checks memory when uncertain
3. **Learning** - Saves new info automatically

---

## 10. CLI Reference

```bash
# Basic usage
deepagents

# Model selection
deepagents --model claude-opus-4-5-20251101
deepagents --model gpt-4o

# Agent management
deepagents list                    # List all agents
deepagents --agent mybot            # Use specific agent

# Human-in-the-loop
deepagents --auto-approve           # Skip approval prompts

# Remote sandboxes
deepagents --sandbox modal          # Run in Modal
deepagents --sandbox runloop        # Run in Runloop
deepagents --sandbox daytona        # Run in Daytona
deepagents --sandbox-id dbx_123     # Reuse existing sandbox

# Skills management
deepagents skills create my-skill
deepagents skills list
deepagents skills info my-skill
```

---

## 11. Middleware Architecture

### Built-in Middleware

| Middleware | Purpose | Tools Provided |
|------------|---------|----------------|
| `TodoListMiddleware` | Planning | `write_todos`, `read_todos` |
| `FilesystemMiddleware` | Context management | `ls`, `read_file`, `write_file`, `edit_file` |
| `SubAgentMiddleware` | Delegation | `task` (spawn subagents) |

### Custom Middleware Example

```python
from langchain.agents import create_agent
from deepagents.middleware.filesystem import FilesystemMiddleware
from deepagents.backends import CompositeBackend, StateBackend, StoreBackend

store = InMemoryStore()

agent = create_agent(
    model="claude-sonnet-4-5-20250929",
    store=store,
    middleware=[
        FilesystemMiddleware(
            backend=lambda rt: CompositeBackend(
                default=StateBackend(rt),
                routes={"/memories/": StoreBackend(rt)}
            ),
            custom_tool_descriptions={
                "ls": "Use ls when you need to explore the filesystem structure",
                "read_file": "Use read_file to examine file contents",
            }
        ),
    ],
)
```

---

## 12. Streaming & Deployment

### Streaming

```python
# Stream tokens
for chunk in agent.stream({"messages": [{"role": "user", "content": "..."}]}):
    print(chunk)

# Stream events
async for event in agent.astream_events(
    {"messages": [{"role": "user", "content": "..."}]},
    version="v1"
):
    print(event)
```

### LangGraph Integration

Since `create_deep_agent` returns a `CompiledStateGraph`:

- Works with LangGraph streaming
- Compatible with LangGraph Studio
- Supports all checkpointer implementations
- Works with LangGraph deployment options

---

## 13. Security Model

> "Deep Agents follows a 'trust the LLM' model. The agent can do anything its tools allow. Enforce boundaries at the tool/sandbox level, not by expecting the model to self-police."

**Best practices:**
- Use sandboxing for shell execution
- Implement human-in-the-loop for destructive operations
- Validate tool outputs
- Use principle of least privilege for API keys

---

## 14. Resources

| Resource | URL |
|----------|-----|
| Official Docs | https://docs.langchain.com/oss/python/deepagents/overview |
| GitHub Repo | https://github.com/langchain-ai/deepagents |
| GitHub Examples | https://github.com/langchain-ai/deepagents/tree/main/examples |
| Quickstart | https://docs.langchain.com/oss/python/deepagents/quickstart |
| Customization | https://docs.langchain.com/oss/python/deepagents/customization |
| CLI Docs | https://docs.langchain.com/oss/python/deepagents/cli |
| Middleware | https://docs.langchain.com/oss/python/deepagents/middleware |
| LangChain Academy | https://academy.langchain.com/courses/deep-agents |
| PyPI Package | https://pypi.org/project/deepagents/ |

### Related Projects

- **deepagentsjs** - TypeScript version: https://github.com/langchain-ai/deepagentsjs
- **deep-agents-ui** - UI for DeepAgents: https://github.com/langchain-ai/deep-agents-ui
- **deep-agents-from-scratch** - Tutorial notebooks: https://github.com/langchain-ai/deep-agents-from-scratch

---

## 15. Common Patterns

### Research Agent

```python
research_agent = create_deep_agent(
    tools=[internet_search],
    system_prompt="You are an expert researcher. Plan, research, and report.",
    subagents=[{
        "name": "deep-research",
        "description": "Conducts in-depth research",
        "tools": [internet_search],
    }]
)
```

### Coding Assistant

```python
from deepagents.backends import FilesystemBackend

coding_agent = create_deep_agent(
    backend=FilesystemBackend(root_dir="."),
    interrupt_on={"write_file": True, "edit_file": True},
    skills=["./skills/"]
)
```

### Data Analysis Agent

```python
from langchain_experimental.tools import PythonREPLTool

analysis_agent = create_deep_agent(
    tools=[PythonREPLTool()],
    system_prompt="You are a data analyst. Use Python to analyze data.",
    subagents=[{
        "name": "visualization",
        "description": "Creates charts and plots",
        "tools": [PythonREPLTool()],
    }]
)
```

---

*Document version: 2026-02-09*
*Based on DeepAgents Python SDK*
