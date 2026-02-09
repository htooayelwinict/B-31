# External References and Best Practices

## Primary Documentation

| Resource | URL | Key Sections |
|----------|-----|--------------|
| **DeepAgents Docs** | https://docs.langchain.com/oss/python/deepagents/overview | All capabilities |
| **DeepAgents GitHub** | https://github.com/langchain-ai/deepagents | Examples, source |
| **LangGraph Docs** | https://langchain-ai.github.io/langgraph/ | State management |
| **LangChain Agents** | https://python.langchain.com/docs/tutorials/agents/ | Tool patterns |

## Key Reference Patterns

### 1. create_deep_agent() Signature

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

### 2. Subagent Definition

```python
subagents = [
    {
        "name": "research-agent",
        "description": "Conducts deep research on specific topics",
        "system_prompt": "You are a research specialist...",
        "tools": [internet_search],
        "model": "openai:gpt-4.1",  # Optional override
    }
]
```

### 3. CompositeBackend Pattern

```python
from deepagents.backends import CompositeBackend, StateBackend, StoreBackend

composite_backend = lambda rt: CompositeBackend(
    default=StateBackend(rt),  # Ephemeral
    routes={
        "/memories/": StoreBackend(rt),  # Persistent
    }
)

agent = create_deep_agent(
    backend=composite_backend,
    store=InMemoryStore()
)
```

### 4. Human-in-the-Loop Pattern

```python
from langgraph.checkpoint.memory import MemorySaver

checkpointer = MemorySaver()

agent = create_deep_agent(
    interrupt_on={
        "delete_file": True,
        "send_email": {"allowed_decisions": ["approve", "reject"]},
    },
    checkpointer=checkpointer
)

# Must use thread_id for persistence
result = agent.invoke(
    {"messages": [{"role": "user", "content": "..."}]},
    config={"configurable": {"thread_id": "user-123"}}
)
```

### 5. Memory/AGENTS.md Pattern

```python
from deepagents.backends.utils import create_file_data

with open("AGENTS.md", "r") as f:
    agents_md = f.read()

agent = create_deep_agent(
    memory=["/AGENTS.md"],
    checkpointer=MemorySaver()
)

result = agent.invoke(
    {
        "messages": [{"role": "user", "content": "..."}],
        "files": {"/AGENTS.md": create_file_data(agents_md)}
    },
    config={"configurable": {"thread_id": "123456"}}
)
```

### 6. Skill Loading Pattern

```python
agent = create_deep_agent(
    skills=["./skills/"],
    checkpointer=MemorySaver()
)

# Skills must be in directory structure:
# skills/
# └── my-skill/
#     └── SKILL.md
```

### 7. Tool Definition Pattern

```python
from langchain_core.tools import tool

@tool
def my_tool(param: str) -> str:
    """Tool description for LLM."""
    return f"Result: {param}"

# Or from function
def my_function(query: str) -> str:
    """Also works as tool with proper docstring."""
    return query

agent = create_deep_agent(tools=[my_tool, my_function])
```

## Context Management Best Practices

From blog insights:
1. **Offload large outputs** - Save to `/tmp/` or similar
2. **Summarize at 85%** - Trigger summarization before context overflow
3. **Store in files** - Use filesystem for intermediate results
4. **Reference paths** - Return file paths, not full content

## Subagent Best Practices

1. **Focused scope** - Each subagent has single responsibility
2. **Clear descriptions** - LLM uses description to decide when to delegate
3. **Tool isolation** - Subagents only get tools they need
4. **Model selection** - Use faster models for simple subagents

## Skill Best Practices

1. **Progressive disclosure** - Start with overview, details in sections
2. **Examples first** - Show usage before explanation
3. **Code-complete** - Include copy-pasteable examples
4. **Tool requirements** - Specify allowed-tools in frontmatter

## Security Best Practices

1. **Trust the LLM model** - Enforce boundaries at tool level
2. **Sandbox execution** - Use Docker/firejail for shell commands
3. **HITL for destructive** - Require approval for write/delete operations
4. **API key rotation** - Don't hardcode keys
5. **Principle of least privilege** - Minimal scopes for all keys

## Model Selection Guide

| Model | Context | Speed | Best For | Cost |
|-------|---------|-------|----------|------|
| claude-opus-4-5 | 200K | Slow | Research, planning | High |
| claude-sonnet-4-5 | 200K | Medium | General coding | Medium |
| gpt-4.1 | 128K | Medium | Analysis, tools | High |
| gpt-4o | 128K | Fast | Code, quick tasks | Low |
| gemini-3-pro | 1M+ | Fast | Large context | Low |

## Testing Strategies

1. **Unit tests** - Test each tool independently
2. **Integration tests** - Test subagent delegation
3. **E2E tests** - Test full workflows
4. **Mock tools** - Avoid external calls in tests
5. **Assert state** - Check state after each phase

## Deployment Considerations

1. **Checkpointing** - Use PostgresSaver for production
2. **LangSmith** - Enable tracing for debugging
3. **Rate limits** - Implement backoff for API calls
4. **Timeouts** - Set timeouts for all tool calls
5. **Fallbacks** - Retry logic for transient failures
