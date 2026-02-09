# DeepAgents Comprehensive Architecture Plan

## Summary

Design and implement a production-ready DeepAgents-based multi-agent system that leverages ALL DeepAgents capabilities including planning, filesystem operations, sub-agent delegation, custom tools, composite backends, human-in-the-loop controls, skills system, and persistent memory.

## Goals

- Create complete directory structure for DeepAgents project
- Define 4 specialized subagents (research, code, analysis, general)
- Implement 5+ core skills (dev, docs, testing, debug, deployment)
- Configure CompositeBackend for context management (StateBackend + StoreBackend + FilesystemBackend)
- Set up human-in-the-loop for sensitive operations
- Create memory system with AGENTS.md for persistent context
- Build custom tool integrations (web search, code execution, etc.)

## Scope

### In Scope
- Complete src/ structure with agent factory and tool definitions
- Subagent configurations with specialized tools and prompts
- Skills directory with SKILL.md files for each capability
- Memory system configuration (global + project AGENTS.md)
- CompositeBackend routing (ephemeral, persistent, filesystem)
- Human-in-the-loop interrupt configuration
- Custom tools (web search, code exec, git operations)
- Example workflows and invocation patterns
- Documentation and verification tests

### Out of Scope
- UI/frontend (CLI-only initially)
- Remote sandbox deployment (Modal/Runloop/Daytona)
- LangSmith integration configuration
- Production deployment/monitoring
- Authentication/authorization

## Risk Assessment

| Risk | Level | Mitigation |
|------|-------|------------|
| DeepAgents API changes | Medium | Pin specific version, document patterns |
| Context overflow (20k+ tokens) | High | Implement offload at 85% threshold |
| Subagent infinite loops | Medium | Set max_iterations, timeout handlers |
| Filesystem tool conflicts | Low | Use virtual_mode for isolation |
| Memory corruption | Low | Backup AGENTS.md, validation on read |

## Phases Overview

| Phase | Name | Objective | Est. Effort |
|-------|------|-----------|-------------|
| 1 | Project Structure | Create dirs, config, core files | 4 hours |
| 2 | Subagents | Define 4 specialized subagents | 4 hours |
| 3 | Skills System | Create 5+ skill packages | 6 hours |
| 4 | Tools & Backend | Custom tools + CompositeBackend | 4 hours |
| 5 | Memory & HITL | AGENTS.md + interrupt config | 3 hours |
| 6 | Workflows & Testing | Example invocations + tests | 4 hours |

## Files to Create

| File | Purpose |
|------|---------|
| `src/__init__.py` | Package init |
| `src/agents/__init__.py` | Agent factory exports |
| `src/agents/subagents.py` | Subagent definitions |
| `src/agents/orchestrator.py` | Main agent with subagents |
| `src/tools/__init__.py` | Tool exports |
| `src/tools/web.py` | Web search tools |
| `src/tools/code.py` | Code execution tools |
| `src/tools/git.py` | Git operation tools |
| `src/backend.py` | CompositeBackend config |
| `src/memory.py` | Memory/AGENTS.md handling |
| `skills/development/SKILL.md` | Dev workflow skill |
| `skills/documentation/SKILL.md` | Documentation skill |
| `skills/testing/SKILL.md` | Testing skill |
| `skills/debugging/SKILL.md` | Debug skill |
| `skills/deployment/SKILL.md` | Deployment skill |
| `memories/AGENTS.md` | Global agent memory |
| `.deepagents/AGENTS.md` | Project-specific memory |
| `pyproject.toml` | Dependencies |
| `examples/basic_usage.py` | Basic invocation |
| `examples/subagent_delegation.py` | Delegation demo |
| `examples/human_in_the_loop.py` | HITL demo |
| `tests/test_agents.py` | Agent tests |
| `tests/test_tools.py` | Tool tests |

## Dependencies

- Python 3.11+
- deepagents>=0.1.0
- langchain>=0.1.0
- langgraph>=0.2.0
- langchain-openai or langchain-anthropic
- tavily (for web search)
- Optional: rich (CLI formatting)
