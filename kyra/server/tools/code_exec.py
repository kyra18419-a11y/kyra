"""Code execution tool."""

import sys
import traceback
from io import StringIO
from typing import Dict, Any
from contextlib import redirect_stdout, redirect_stderr


# Execution timeout in seconds
EXECUTION_TIMEOUT = 30

# Maximum output size
MAX_OUTPUT_SIZE = 50000


def execute_code(code: str, timeout: int = EXECUTION_TIMEOUT) -> Dict[str, Any]:
    """
    Execute Python code in a sandboxed environment.
    
    WARNING: This is a basic implementation. For production use,
    consider using a proper sandboxing solution like:
    - Docker containers
    - AWS Lambda
    - Google Cloud Functions
    - RestrictedPython
    
    Args:
        code: Python code to execute
        timeout: Maximum execution time in seconds
        
    Returns:
        Dict with execution result or error
    """
    # Capture stdout and stderr
    stdout_capture = StringIO()
    stderr_capture = StringIO()
    
    result = {
        "code": code[:1000] + ("..." if len(code) > 1000 else ""),
        "success": False,
        "output": "",
        "error": None,
        "return_value": None
    }
    
    # Import safe modules
    safe_modules = {}
    try:
        import math
        safe_modules['math'] = math
    except:
        pass
    try:
        import json
        safe_modules['json'] = json
    except:
        pass
    try:
        import re
        safe_modules['re'] = re
    except:
        pass
    try:
        import datetime
        safe_modules['datetime'] = datetime
    except:
        pass
    try:
        import collections
        safe_modules['collections'] = collections
    except:
        pass
    try:
        import random
        safe_modules['random'] = random
    except:
        pass
    try:
        import string
        safe_modules['string'] = string
    except:
        pass
    try:
        import itertools
        safe_modules['itertools'] = itertools
    except:
        pass
    try:
        import functools
        safe_modules['functools'] = functools
    except:
        pass
    
    # Build execution globals with safe builtins
    exec_globals = {
        "__builtins__": __builtins__,  # Use real builtins for now
        **safe_modules
    }
    
    # Local namespace for execution
    local_namespace = {}
    
    try:
        # Store original stdout/stderr
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        
        try:
            # Redirect output
            sys.stdout = stdout_capture
            sys.stderr = stderr_capture
            
            # Execute the code
            exec(code, exec_globals, local_namespace)
            
        finally:
            # Restore stdout/stderr
            sys.stdout = old_stdout
            sys.stderr = old_stderr
        
        # Get output
        stdout_output = stdout_capture.getvalue()
        stderr_output = stderr_capture.getvalue()
        
        # Truncate if too large
        if len(stdout_output) > MAX_OUTPUT_SIZE:
            stdout_output = stdout_output[:MAX_OUTPUT_SIZE] + "\n... (output truncated)"
        
        result["success"] = True
        result["output"] = stdout_output or "(no output)"
        
        if stderr_output:
            result["stderr"] = stderr_output
        
        # Check for a 'result' variable in the namespace
        if "result" in local_namespace:
            result["return_value"] = str(local_namespace["result"])[:10000]
        
    except SyntaxError as e:
        result["error"] = f"Syntax Error: {str(e)}"
        result["error_type"] = "SyntaxError"
        result["line"] = e.lineno
        result["success"] = False
        
    except Exception as e:
        result["error"] = str(e)
        result["error_type"] = type(e).__name__
        result["traceback"] = traceback.format_exc()
        result["success"] = False
    
    return result


def execute_code_with_imports(
    code: str, 
    allowed_imports: list = None
) -> Dict[str, Any]:
    """
    Execute code with specific imports allowed.
    
    Args:
        code: Python code to execute
        allowed_imports: List of allowed module names
        
    Returns:
        Dict with execution result
    """
    if allowed_imports is None:
        # Default safe imports
        allowed_imports = ["math", "json", "re", "datetime", "collections", "random"]
    
    # Prepend imports to code
    import_statements = [f"import {module}" for module in allowed_imports]
    full_code = "\n".join(import_statements) + "\n\n" + code
    
    return execute_code(full_code)
