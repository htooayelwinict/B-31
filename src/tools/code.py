"""
Code execution tools with sandboxing.
"""

import sys
import io
from contextlib import redirect_stdout, redirect_stderr
from typing import Any


def execute_python(code: str) -> str:
    """Execute Python code in a sandboxed environment.
    
    Args:
        code: Python code to execute
        
    Returns:
        Output (stdout + stderr) or error message
    """
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()
    
    # Limited globals for safety
    safe_globals: dict[str, Any] = {
        "__builtins__": {
            "print": print,
            "len": len,
            "range": range,
            "str": str,
            "int": int,
            "float": float,
            "list": list,
            "dict": dict,
            "set": set,
            "tuple": tuple,
            "bool": bool,
            "None": None,
            "True": True,
            "False": False,
            "sum": sum,
            "min": min,
            "max": max,
            "sorted": sorted,
            "enumerate": enumerate,
            "zip": zip,
            "map": map,
            "filter": filter,
            "abs": abs,
            "round": round,
            "isinstance": isinstance,
            "type": type,
        }
    }
    
    try:
        with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
            exec(code, safe_globals)
        
        output = stdout_capture.getvalue()
        errors = stderr_capture.getvalue()
        
        result = []
        if output:
            result.append(f"Output:\n{output}")
        if errors:
            result.append(f"Stderr:\n{errors}")
        
        return "\n".join(result) if result else "(no output)"
        
    except Exception as e:
        return f"Execution error: {type(e).__name__}: {e}"


def analyze_code(code: str) -> str:
    """Basic static analysis of Python code.
    
    Args:
        code: Python code to analyze
        
    Returns:
        Analysis results
    """
    import ast
    
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return f"Syntax error: {e}"
    
    # Count elements
    functions = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    classes = [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
    imports = [
        node.names[0].name if isinstance(node, ast.Import) else node.module
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
    ]
    
    lines = code.count("\n") + 1
    
    return f"""Code Analysis:
- Lines: {lines}
- Functions: {len(functions)} ({', '.join(functions) if functions else 'none'})
- Classes: {len(classes)} ({', '.join(classes) if classes else 'none'})
- Imports: {len(imports)} ({', '.join(str(i) for i in imports if i) if imports else 'none'})
"""
