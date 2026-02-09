# Requirements: DeepAgents Comprehensive Architecture

## Core Requirements

### 1. Use ALL DeepAgents Capabilities

| Capability | Requirement | Implementation |
|------------|-------------|----------------|
| **Planning** | TodoListMiddleware | `write_todos`, `read_todos` for task breakdown |
| **Filesystem** | FilesystemMiddleware | `ls`, `read_file`, `write_file`, `edit_file`, `glob`, `grep` |
| **Sub-agents** | SubAgentMiddleware | 4 specialized subagents for delegation |
| **Custom Tools** | Tool injection | Web search, code exec, git ops, etc. |
| **Backends** | CompositeBackend | StateBackend (temp) + StoreBackend (/memories/) + FilesystemBackend (working dir) |
| **Human-in-the-Loop** | interrupt_on | Approval for destructive ops |
| **Skills** | Progressive disclosure | Skill directories loaded at runtime |
| **Memory** | AGENTS.md | Persistent context across sessions |

### 2. Subagent Requirements

#### Research Agent
- **Purpose**: Deep research on topics, documentation lookup
- **Tools**: web_search, read_url, tavily_search
- **Model**: Prefer high-context model (claude-opus or gpt-4.1)
- **System Prompt**: Focus on thorough research, multiple sources, citations

#### Code Agent
- **Purpose**: Code analysis, generation, review, refactoring
- **Tools**: read_file, write_file, edit_file, grep, glob, execute_python
- **Model**: claude-sonnet-4-5 or gpt-4o (balance of speed/quality)
- **System Prompt**: Follow project conventions, write clean code

#### Analysis Agent
- **Purpose**: Data processing, visualization, insights
- **Tools**: python_repl, pandas_tools, matplotlib_tools
- **Model**: claude-sonnet or gpt-4o
- **System Prompt**: Statistical rigor, clear visualizations

#### General Agent
- **Purpose**: Context isolation, generic tasks
- **Tools**: All filesystem tools
- **Model**: Default model
- **System Prompt**: Helpful assistant, delegate when appropriate

### 3. Skills Requirements

| Skill | Purpose | Key Features |
|-------|---------|--------------|
| **development** | Project setup, coding | Create files, run tests, lint |
| **documentation** | Doc writing | Generate README, API docs |
| **testing** | QA workflows | Run tests, coverage, TDD |
| **debugging** | Troubleshooting | Stack trace analysis, log reading |
| **deployment** | CI/CD, deploy | Docker, env config, push |

### 4. Backend Requirements

**CompositeBackend routing:**

| Path Pattern | Backend | Purpose |
|--------------|---------|---------|
| `/` (default) | StateBackend | Ephemeral session data |
| `/memories/*` | StoreBackend | Long-term persistent storage |
| `./` (working dir) | FilesystemBackend | Local project files |

### 5. Context Management Requirements

Based on blog insights:
- **Offload threshold**: When context > 20k tokens
- **Trigger point**: 85% of context window
- **Strategy**:
  1. Large outputs -> save to files
  2. Summarize old messages
  3. Keep only recent + summary in working context

### 6. Human-in-the-Loop Requirements

**Operations requiring approval:**
- `write_file` (for existing files)
- `edit_file`
- `execute` (shell commands)
- `delete_file`
- `git_push` or similar destructive ops

**Configurable per tool:**
```python
interrupt_on={
    "write_file": {"allowed_decisions": ["approve", "edit", "reject"]},
    "execute": {"allowed_decisions": ["approve", "reject"]},
    "read_file": False,  # No interrupt needed
}
```

### 7. Memory Requirements

**Global AGENTS.md** (`~/.deepagents/<agent_name>/AGENTS.md`):
- Agent personality
- Coding preferences universal to all projects
- Tool usage patterns

**Project AGENTS.md** (`.deepagents/AGENTS.md`):
- Project architecture
- Conventions specific to this codebase
- Deployment processes

### 8. Tool Requirements

#### Web Search
- tavily integration or fallback
- Configurable max_results
- Topic filtering (general, news, finance)

#### Code Execution
- Python REPL with timeout
- Capture stdout/stderr
- Error handling

#### Git Operations
- status, diff, commit
- Non-destructive only by default
- Push requires HITL approval

## Acceptance Criteria

1. All subagents spawnable via `task` tool
2. Skills loadable and discoverable
3. CompositeBackend routes correctly
4. HITL interrupts fire on sensitive ops
5. AGENTS.md content loads into context
6. Context offloads at 85% threshold
7. All tools functional and tested
8. Example workflows run successfully
