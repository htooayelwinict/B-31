# Research: DeepAgents Best Practices and Implementation Patterns

**Date:** 2026-02-09
**Query:** DeepAgents best practices and implementation patterns
**Context:** Python DeepAgents SDK (built on LangChain/LangGraph)

## Executive Summary

DeepAgents is LangChain's open-source agent harness providing planning, subagent spawning, and filesystem-based context management. Key best practices include: (1) Use subagents for context isolation on multi-step tasks, (2) Configure CompositeBackend for hybrid ephemeral/persistent storage, (3) Structure SKILL.md with frontmatter metadata and progressive disclosure, (4) Use interrupt_on with checkpointer for human-in-the-loop, (5) Monitor compression thresholds to prevent context rot.

## Key Findings

### 1. Subagent Structure

**Why use subagents:**
- Solve context bloat - main agent receives final result, not intermediate tool calls
- Specialized domains need custom instructions/tools
- Tasks requiring different model capabilities
- Keep main agent focused on high-level coordination

**When NOT to use subagents:**
- Simple, single-step tasks
- When maintaining intermediate context is important
- When overhead outweighs benefits

**Subagent configuration:**
```python
research_subagent = {
    # Required fields
    "name": "research-agent",  # Unique identifier, used in task() tool
    "description": "Conducts in-depth research using web search and synthesizes findings",
    "system_prompt": "You are a thorough researcher...",
    "tools": [internet_search],

    # Optional fields
    "model": "openai:gpt-4.1",  # Override main agent model
    "middleware": [],
    "interrupt_on": {},
    "skills": ["/skills/research/"],  # Does NOT inherit from main agent
}
```

**Best practices:**
- Write clear, specific descriptions (not "Does finance stuff")
- Keep system prompts detailed with tool usage guidance
- Minimize tool sets - only what's needed
- Choose models by task (Claude for long context, GPT for numerical analysis)
- Instruct subagents to return summaries, not raw data

### 2. CompositeBackend Configuration

**Four built-in backends:**

| Backend | Description | Best For |
|---------|-------------|----------|
| StateBackend | Ephemeral, in LangGraph state | Scratch pad, single thread |
| FilesystemBackend | Local disk access | Local projects, CI sandboxes |
| StoreBackend | LangGraph store, cross-thread | Long-term memories |
| CompositeBackend | Routes paths to different backends | Hybrid storage needs |

**CompositeBackend example:**
```python
from deepagents import create_deep_agent
from deepagents.backends import CompositeBackend, StateBackend, StoreBackend
from langgraph.store.memory import InMemoryStore

composite_backend = lambda rt: CompositeBackend(
    default=StateBackend(rt),  # Ephemeral by default
    routes={
        "/memories/": StoreBackend(rt),  # Persisted across threads
        "/data/": FilesystemBackend(root_dir="/deepagents/data", virtual_mode=True),
    }
)

agent = create_deep_agent(
    backend=composite_backend,
    store=InMemoryStore()  # Store passed to create_deep_agent, not backend
)
```

**Routing behavior:**
- `/workspace/plan.md` -> StateBackend (ephemeral)
- `/memories/agent.md` -> StoreBackend (persistent)
- Longer prefixes win (`/memories/projects/` overrides `/memories/`)

### 3. SKILL.md Format

**Skills structure:**
- Directory of folders, each with `SKILL.md`
- Progressive disclosure: only loaded when agent determines skill is useful
- Can include scripts, docs, templates, other resources

**SKILL.md template:**
```markdown
---
name: langgraph-docs
description: Use this skill for requests related to LangGraph to fetch relevant documentation.
---

# langgraph-docs

## Overview
This skill explains how to access LangGraph Python documentation.

## Instructions

### 1. Fetch the Documentation Index
Use the fetch_url tool to read:
https://docs.langchain.com/llms.txt

### 2. Select Relevant Documentation
Based on the question, identify 2-4 most relevant documentation URLs. Prioritize:
- Specific how-to guides for implementation questions
- Core concept pages for understanding questions
- Tutorials for end-to-end examples

### 3. Fetch Selected Documentation
Use fetch_url to read the selected URLs.

### 4. Provide Accurate Guidance
After reading the documentation, complete the user's request.
```

**Tools vs Skills:**
- Use skills when there's a lot of context to reduce tokens in system prompt
- Use skills to bundle capabilities into larger actions
- Use tools if agent doesn't have filesystem access

### 4. Human-in-the-Loop Configuration

**Basic setup (checkpointer REQUIRED):**
```python
from langgraph.checkpoint.memory import MemorySaver

checkpointer = MemorySaver()

agent = create_deep_agent(
    tools=[delete_file, read_file, send_email],
    interrupt_on={
        "delete_file": True,  # Default: approve, edit, reject
        "read_file": False,   # No interrupts
        "send_email": {"allowed_decisions": ["approve", "reject"]},  # No editing
    },
    checkpointer=checkpointer  # Required!
)
```

**Decision types:**
- `"approve"` - Execute with original arguments
- `"edit"` - Modify arguments before execution
- `"reject"` - Skip execution

**Handling interrupts:**
```python
config = {"configurable": {"thread_id": str(uuid.uuid4())}}

result = agent.invoke({
    "messages": [{"role": "user", "content": "Delete temp.txt"}]
}, config=config)

if result.get("__interrupt__"):
    interrupts = result["__interrupt__"][0].value
    action_requests = interrupts["action_requests"]

    # Display and get decisions
    decisions = [{"type": "approve"}]

    # Resume with same config!
    result = agent.invoke(
        Command(resume={"decisions": decisions}),
        config=config
    )
```

**Subagent interrupts:**
- Each subagent can have its own `interrupt_on` configuration
- Overrides main agent's settings
- Same handling pattern

### 5. Common Pitfalls

| Pitfall | Solution |
|---------|----------|
| Context fills up despite subagents | Instruct subagents to return concise results |
| Subagent not being called | Make descriptions more specific, instruct main agent to delegate |
| Wrong subagent selected | Differentiate clearly in descriptions |
| HITL not working | Ensure checkpointer is configured |
| Skills not loading | Check paths are relative to backend root, use forward slashes |
| State not persisting | Use appropriate backend for persistence needs |

## Context Management Deep Dive

**Three compression techniques:**

1. **Offloading large tool results:** Automatically offloads responses >20,000 tokens to filesystem
2. **Offloading large tool inputs:** At 85% of context window, truncates old write/edit arguments
3. **Summarization:** When offloading insufficient, compresses message history with structured summary

**Default thresholds:**
- Large result offload: 20,000 tokens
- Input offload/summarization: 85% of context window

**Testing recoverability:**
```python
# Force frequent compression for testing (10-20% instead of 85%)
# Amplifies signal from individual features

# Needle-in-haystack test:
# 1. Embed fact early in conversation
# 2. Force summarization
# 3. Require fact retrieval later (must use filesystem search)
```

**Monitoring goal drift:**
- Agent asks for clarification after summarization
- Agent mistakenly declares task complete
- Solution: Force frequent summarization on sample datasets to surface failures

## Recommended Approach

### Option A: Single Agent with Subagents (Recommended)
**Pros:**
- Built-in context isolation
- Progressive disclosure with skills
- Specialized instructions per subagent

**Implementation:**
```python
from deepagents import create_deep_agent
from langgraph.checkpoint.memory import MemorySaver

subagents = [
    {
        "name": "researcher",
        "description": "Conducts in-depth research using web search",
        "system_prompt": """You are a thorough researcher. Return:
        1. Summary (2-3 paragraphs)
        2. Key findings (bullet points)
        3. Sources (with URLs)
        Keep under 500 words.""",
        "tools": [web_search],
    },
    {
        "name": "writer",
        "description": "Writes polished reports from research",
        "system_prompt": "Create professional reports from provided insights",
        "tools": [format_document],
    },
]

agent = create_deep_agent(
    model="claude-sonnet-4-5-20250929",
    system_prompt="You coordinate research and reporting. Delegate to subagents.",
    subagents=subagents,
    checkpointer=MemorySaver(),
)
```

### Option B: Custom LangGraph Graph
**Use when:**
- Need complete control over state transitions
- Complex multi-agent orchestration
- Custom routing logic

## Security Considerations

- **Sandbox filesystem operations:** Use `virtual_mode=True` with FilesystemBackend
- **Policy wrappers:** Implement deny_prefixes for protected paths
- **Human approval:** Configure interrupt_on for destructive operations (DELETE, DROP, etc.)
- **Tool minimization:** Only give subagents tools they need

## Performance Considerations

- **Compression overhead:** Summarization adds latency but prevents context rot
- **Filesystem access:** StateBackend fastest, StoreBackend for persistence
- **Subagent spawning:** Adds overhead but reduces main agent context bloat
- **Skills loading:** Progressive disclosure reduces initial token load

## Packages/Dependencies

| Package | Purpose | Install |
|---------|---------|---------|
| deepagents | Core SDK | `pip install deepagents` |
| langchain | Core building blocks | `pip install langchain` |
| langgraph | Runtime for execution | `pip install langgraph` |

## References

- [DeepAgents Overview](https://docs.langchain.com/oss/python/deepagents/)
- [Subagents Guide](https://docs.langchain.com/oss/python/deepagents/subagents)
- [Backends Guide](https://docs.langchain.com/oss/python/deepagents/backends)
- [Skills Guide](https://docs.langchain.com/oss/python/deepagents/skills)
- [Human-in-the-Loop](https://docs.langchain.com/oss/python/deepagents/human-in-the-loop)
- [Context Management Blog](https://blog.langchain.com/context-management-for-deepagents/)

## Unresolved Questions

- How to implement custom policy wrappers for enterprise security rules?
- What's the recommended pattern for multi-tenant agent deployments?
- How to effectively monitor and debug subagent selection in production?
