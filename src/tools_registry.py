"""
Tools Registry - Central registration of all agent tools.

Provides tool specs for LLM function calling and tool execution.
"""

import inspect
from typing import Callable, Dict, Any, List, Optional

# Import all tools
from src.tools.filesystem import (
    read_file, write_file, list_dir, delete_file,
    read_memory, write_memory, list_skills, read_skill
)
from src.tools.code import execute_python, analyze_code
from src.tools.git import git_status, git_diff, git_log, git_init


def function_to_tool_spec(func: Callable) -> Dict[str, Any]:
    """Convert a Python function to OpenAI tool spec format."""
    sig = inspect.signature(func)
    doc = func.__doc__ or ""
    
    # Parse docstring for description
    lines = doc.strip().split("\n")
    description = lines[0] if lines else func.__name__
    
    # Build parameters from signature
    properties = {}
    required = []
    
    for name, param in sig.parameters.items():
        param_type = "string"  # Default type
        param_desc = f"Parameter {name}"
        
        # Try to get type from annotation
        if param.annotation != inspect.Parameter.empty:
            if param.annotation == str:
                param_type = "string"
            elif param.annotation == int:
                param_type = "integer"
            elif param.annotation == float:
                param_type = "number"
            elif param.annotation == bool:
                param_type = "boolean"
            elif hasattr(param.annotation, "__origin__"):
                # Handle Optional[str] etc
                param_type = "string"
        
        properties[name] = {"type": param_type, "description": param_desc}
        
        # Check if required (no default value)
        if param.default == inspect.Parameter.empty:
            required.append(name)
    
    return {
        "type": "function",
        "function": {
            "name": func.__name__,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            }
        }
    }


# All available tools
ALL_TOOLS: List[Callable] = [
    # Filesystem
    read_file,
    write_file,
    list_dir,
    delete_file,
    # Memory & Skills
    read_memory,
    write_memory,
    list_skills,
    read_skill,
    # Code
    execute_python,
    analyze_code,
    # Git
    git_status,
    git_diff,
    git_log,
    git_init,
]

# Tool name -> function mapping
TOOLS_MAP: Dict[str, Callable] = {func.__name__: func for func in ALL_TOOLS}

# Tool specs for LLM function calling
TOOL_SPECS: List[Dict[str, Any]] = [function_to_tool_spec(func) for func in ALL_TOOLS]


def get_tool(name: str) -> Optional[Callable]:
    """Get a tool function by name."""
    return TOOLS_MAP.get(name)


def execute_tool(name: str, arguments: Dict[str, Any]) -> str:
    """Execute a tool by name with given arguments."""
    func = get_tool(name)
    if not func:
        return f"Error: Unknown tool '{name}'"
    
    try:
        result = func(**arguments)
        return str(result) if result is not None else "Success (no output)"
    except Exception as e:
        return f"Error executing {name}: {e}"


__all__ = [
    "ALL_TOOLS",
    "TOOLS_MAP", 
    "TOOL_SPECS",
    "get_tool",
    "execute_tool",
    "function_to_tool_spec",
]
