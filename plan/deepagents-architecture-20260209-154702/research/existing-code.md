# Existing Code Analysis

## Current Project Structure

```
B-31/
├── .claude/              # Claude Code config (agents, commands, skills)
│   ├── agents/           # 13 agent definitions
│   ├── commands/         # 11 slash commands
│   ├── skills/           # 17 skill packages
│   └── workflows/        # 4 workflow docs
├── docs/                 # Reference documentation
│   └── DEEPAGENTS_REFERENCE.md
├── plan/                 # Plan storage
└── .env                  # API keys
```

## Relevant Existing Patterns

### 1. Agent Definition Pattern

From `.claude/agents/*.md`:
```yaml
---
name: agent-name
description: |
  Multi-line description with trigger phrases
tools: [Read, Edit, Bash, ...]
model: opus|sonnet|haiku
permissionMode: default|acceptEdits
skills: [skill names]
---
# Agent Name

Instructions...
```

**Key insight**: DeepAgents uses similar pattern but with Python dicts:
```python
{
    "name": "research-agent",
    "description": "Conducts deep research...",
    "system_prompt": "You are a research specialist...",
    "tools": [web_search],
    "model": "openai:gpt-4.1",
}
```

### 2. Skill Structure Pattern

From `.claude/skills/*/SKILL.md`:
```markdown
---
name: skill-name
description: Purpose
allowed-tools: [tool list]
---
# Skill Name

Instructions, examples, best practices
```

**Matches DeepAgents skill format exactly.**

### 3. Existing Skills to Reference

| Skill | Location | Relevance |
|-------|----------|-----------|
| deepagent | `.claude/skills/deepagent/SKILL.md` | DeepAgents basics |
| langgraph | `.claude/skills/langgraph/SKILL.md` | LangGraph patterns |
| project-planning | `.claude/skills/project-planning/SKILL.md` | Planning workflows |
| fullstack-implementation | `.claude/skills/fullstack-implementation/` | Code execution |
| bugfix-and-debug | `.claude/skills/bugfix-and-debug/` | Debug patterns |

### 4. Environment Configuration

`.env` already has:
```
OPENROUTER_API_KEY=...
LANGCHAIN_TRACING=true
LANGCHAIN_API_KEY="your-key"
```

**Need to add**:
- ANTHROPIC_API_KEY or OPENAI_API_KEY
- TAVILY_API_KEY (for web search)

### 5. Python Project Patterns

From `sysadmin_tool` reference (if present):
- Use `src/` layout
- `pyproject.toml` for dependencies
- `__init__.py` for package exports

## Files to Create/Modify

### New Files (all in project root)

```
src/
├── __init__.py
├── agents/
│   ├── __init__.py
│   ├── subagents.py      # 4 subagent definitions
│   ├── orchestrator.py   # Main agent factory
│   └── prompts.py        # System prompt library
├── tools/
│   ├── __init__.py
│   ├── web.py           # Web search tools
│   ├── code.py          # Code exec tools
│   └── git.py           # Git operation tools
├── backend.py           # CompositeBackend factory
├── memory.py            # AGENTS.md handling
├── config.py            # Configuration loading
├── skills/
│   ├── development/
│   │   └── SKILL.md
│   ├── documentation/
│   │   └── SKILL.md
│   ├── testing/
│   │   └── SKILL.md
│   ├── debugging/
│   │   └── SKILL.md
│   └── deployment/
│       └── SKILL.md
├── memories/
│   └── AGENTS.md            # Global agent memory
├── examples/
│   ├── basic_usage.py
│   ├── subagent_delegation.py
│   └── human_in_the_loop.py
├── tests/
│   ├── __init__.py
│   ├── test_agents.py
│   ├── test_tools.py
│   └── conftest.py
├── pyproject.toml
└── README.md
```

## API Key Requirements

Current `.env` has `OPENROUTER_API_KEY`. Need to verify if this works with DeepAgents or need:
- `ANTHROPIC_API_KEY` for Claude models
- `OPENAI_API_KEY` for GPT models
- `TAVILY_API_KEY` for web search

## DeepAgents Version

Reference doc mentions `pip install deepagents`. Need to verify latest version and compatible LangChain/LangGraph versions.

## Existing CLI Integration

`.claude/commands/create-agent.md` exists - should align with our architecture for new agent creation.
