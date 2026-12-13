#!/usr/bin/env python3
"""Runs a Python file (or '-' for stdin) inside the headless editor and prints what it returns."""
import json, sys
from mcp import Mcp
src = sys.stdin.read() if sys.argv[1] == "-" else open(sys.argv[1]).read()
r = Mcp().call("editor_toolset.toolsets.python_scripting.PythonScriptingTools", "execute_python",
               {"script": {"content": src, "language": "Python"}})
for c in r.get("content", []):
    t = c.get("text", "")
    try: t = json.loads(t).get("returnValue", t)
    except (ValueError, AttributeError): pass
    print(t if isinstance(t, str) else json.dumps(t, indent=1))
sys.exit(1 if r.get("isError") else 0)
