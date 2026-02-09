# DeepAgent Contractor

An AI-powered development assistant built on DeepAgents (LangChain/LangGraph). Provides an interactive CLI for workspace management, code generation, Python execution, and git operations.

## Quick Start

```bash
# Install with all dependencies
pip install -e ".[full]"

# Configure environment
cat > .env << EOF
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=qwen/qwen3-coder-next
EOF

# Run interactive shell
deepagent

# Single query mode
deepagent -q "list all files in workspace"
```

## Features

| Feature | Description |
|---------|-------------|
| **Interactive CLI** | Rich terminal with cyber theme, animated banners |
| **Workspace Management** | File operations scoped to `var/workspace/` |
| **Code Execution** | Sandboxed Python execution with analysis |
| **Git Operations** | Status, diff, log, init for version control |
| **Skills System** | Progressive capability disclosure via SKILL.md |
| **Memory System** | Persistent context via `.deepagents/AGENTS.md` |

## Documentation

| Doc | Description |
|-----|-------------|
| [CLAUDE.md](CLAUDE.md) | Development guidance for Claude Code |
| [DEEPAGENTS_REFERENCE](docs/DEEPAGENTS_REFERENCE.md) | DeepAgents framework reference |
| [.claude/README](.claude/README.md) | Claude agent orchestration config |

## Tech Stack

| Component | Technology |
|-----------|------------|
| **Backend** | Python 3.11+, LangChain, LangGraph |
| **Agent Framework** | DeepAgents SDK |
| **LLM Provider** | OpenRouter (supports Claude, GPT, Qwen, etc.) |
| **CLI** | Rich terminal UI with styled panels |
| **Workspace** | Sandboxed filesystem operations |

## Commands

### CLI Usage

```bash
deepagent                    # Start interactive shell
deepagent -q "query"         # Single query
deepagent --no-verbose       # Disable verbose output
deepagent --no-thinking      # Hide thinking display
```

### Shell Commands

| Command | Description |
|---------|-------------|
| `help` | Show command reference |
| `tools` | List available tools |
| `skills` | Show loaded skills |
| `status` | Show workspace status |
| `history` | Show conversation history |
| `verbose on/off` | Toggle verbose output |
| `thinking on/off` | Toggle thinking display |
| `clear` | Clear screen |
| `exit` | Exit shell |

### Development

```bash
# Install dependencies
pip install -e ".[full]"     # All dependencies
pip install -e ".[dev]"      # Dev dependencies only

# Run tests (when configured)
pytest
```

## Architecture

```
src/
├── cli.py                 # Interactive Rich CLI
├── agents/
│   ├── contractor_agent.py # Main agent (Froq pattern)
│   ├── orchestrator.py     # Agent factory
│   └── subagents.py        # Subagent definitions
├── tools/
│   ├── filesystem.py       # File operations
│   ├── code.py             # Python execution
│   └── git.py              # Git operations
├── tools_registry.py       # Central tool registry
├── llm.py                  # OpenRouter LLM factory
├── backend.py              # DeepAgents backend
├── config.py               # Environment config
└── memory.py               # AGENTS.md handling
```

## Tools

| Category | Tools |
|----------|-------|
| **Filesystem** | read_file, write_file, list_dir, delete_file |
| **Memory** | read_memory, write_memory |
| **Skills** | list_skills, read_skill |
| **Code** | execute_python, analyze_code |
| **Git** | git_status, git_diff, git_log, git_init |

## Configuration

Environment variables (`.env`):

```bash
# Required
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=qwen/qwen3-coder-next

# Optional
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
LANGCHAIN_TRACING=true
LANGCHAIN_API_KEY=lsv2_...
```

## Paths

| Path | Purpose |
|------|---------|
| `src/var/workspace/` | Agent file operations sandbox |
| `.deepagents/AGENTS.md` | Persistent agent memory |
| `src/skills/` | Skill packages |

## Design Patterns

- **Froq Pattern**: Clean factories, self-contained agent classes
- **Tool Registry**: Central tool registration with LLM specs
- **Skills System**: Progressive capability via SKILL.md files
- **Safety First**: Sandboxed execution, loop detection, path protection

## License

MIT
