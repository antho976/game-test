#!/usr/bin/env python3
"""Small client for the Unreal MCP server.

  mcp.py list                          toolset names
  mcp.py describe <toolset> [...]      tools and their inputs
  mcp.py call <toolset|-> <tool> [json arguments]
Port: $UE_MCP_PORT, or the one Tools/restart.sh picked. Refuses to talk to the editor of another checkout. Images in replies are saved to Saved/Mcp/.
"""
import base64, json, os, pathlib, sys, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "Saved"
PORT = os.environ.get("UE_MCP_PORT") or ((SAVED / "mcp.port").read_text().strip() if (SAVED / "mcp.port").exists() else "")
if not PORT: sys.exit("No editor was started from this checkout. Run Tools/restart.sh first.")
URL = f"http://127.0.0.1:{PORT}/mcp"
OUT = SAVED / "Mcp"


class Mcp:
    def __init__(self):
        self.session, self.n, self.version = None, 0, None
        r = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "gametest-tools", "version": "1"}})
        self.version, self.info = r["protocolVersion"], r
        self.post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        # Several checkouts run editors on this machine. Work sent to the wrong one would be saved over somebody else's files.
        r = self.call("editor_toolset.toolsets.python_scripting.PythonScriptingTools", "execute_python",
                      {"script": {"content": "import unreal\nunreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())", "language": "Python"}})
        there = json.loads(r["content"][0]["text"])["returnValue"]
        if pathlib.Path(there).resolve() != ROOT: sys.exit(f"The editor on port {PORT} belongs to {there}, not to {ROOT}. Run Tools/restart.sh.")

    def post(self, body):
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.session: h["Mcp-Session-Id"] = self.session
        if self.version: h["Mcp-Protocol-Version"] = self.version
        with urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), h), timeout=600) as r:
            self.session = r.headers.get("Mcp-Session-Id") or self.session
            if "event-stream" not in (r.headers.get("Content-Type") or ""):
                raw = r.read().decode()
                return [json.loads(raw)] if raw.strip() else []
            msgs = []
            for line in r:
                if line.startswith(b"data:") and line[5:].strip():
                    m = json.loads(line[5:]); msgs.append(m)
                    if m.get("id") == body.get("id"): break
            return msgs

    def rpc(self, method, params=None):
        self.n += 1
        for m in self.post({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params or {}}):
            if m.get("id") == self.n:
                if "error" in m: raise RuntimeError(json.dumps(m["error"]))
                return m["result"]
        raise RuntimeError("no reply")

    def tool(self, name, args=None):
        return self.rpc("tools/call", {"name": name, "arguments": args or {}})

    def call(self, toolset, tool, args=None):
        a = {"tool_name": tool, "arguments": args or {}}
        if toolset and toolset != "-": a["toolset_name"] = toolset
        return self.tool("call_tool", a)


def show(result):
    for c in result.get("content", []):
        if c["type"] == "text": print(c["text"])
        elif c["type"] == "image":
            OUT.mkdir(parents=True, exist_ok=True)
            p = OUT / f"{int(time.time()*1000)}.{c['mimeType'].split('/')[-1]}"
            p.write_bytes(base64.b64decode(c["data"])); print("image:", p)
        else: print(c["type"])
    if result.get("isError"): print("TOOL ERROR"); return 1
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    m = Mcp()
    if a[0] == "info": print(json.dumps(m.info, indent=1)); print(json.dumps(m.rpc("tools/list"), indent=1))
    elif a[0] == "list": sys.exit(show(m.tool("list_toolsets")))
    elif a[0] == "describe": sys.exit(show(m.tool("describe_toolsets", {"toolset_names": a[1:]})))
    elif a[0] == "call": sys.exit(show(m.call(a[1], a[2], json.loads(a[3]) if len(a) > 3 else {})))
