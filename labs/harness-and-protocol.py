import json, subprocess, sys

def harness(budget):
    attempts = iter(["def add(a,b): return a-b", "def add(a,b): return a*b", "def add(a,b): return a+b"])  # a scripted "model"
    for step in range(1, budget + 1):
        code = next(attempts)
        check = subprocess.run([sys.executable, "-c", code + "\nassert add(2,3)==5"], capture_output=True)
        print(f"step {step}: {code!r} -> {'pass' if check.returncode == 0 else 'fail'}")
        if check.returncode == 0:
            return
    print("budget exhausted: ask a human")

SERVER = r'''
import json, sys
for line in sys.stdin:
    m = json.loads(line)
    if m["method"] == "tools/list":
        result = {"tools": [{"name": "get_pod", "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}}}}]}
    elif m["method"] == "tools/call":
        result = {"content": [{"type": "text", "text": "pod " + m["params"]["arguments"]["name"] + " is Running"}]}
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": result}), flush=True)
'''

def mcp():
    p = subprocess.Popen([sys.executable, "-c", SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    for i, (method, params) in enumerate([("tools/list", {}), ("tools/call", {"name": "get_pod", "arguments": {"name": "web-1"}})], 1):
        msg = json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params})
        print("->", msg)
        p.stdin.write(msg + "\n"); p.stdin.flush()
        print("<-", p.stdout.readline().strip())
    p.kill()

def search(query):
    verbs, nouns = ["get", "list", "create", "delete", "update"], ["pod", "node", "invoice", "user", "ticket", "deploy"]
    tools = [{"name": f"{v}_{n}", "description": f"{v} a {n}", "schema": {"type": "object"}} for v in verbs for n in nouns]
    words = set(query.split())
    hits = [t for t in tools if words <= set(t["description"].split())]
    size = lambda x: len(json.dumps(x)) // 4
    print(f"all {len(tools)} tools: about {size(tools)} tokens; search {query!r} returns {[t['name'] for t in hits]}: about {size(hits)} tokens")

c = sys.argv[1]
if c == "harness": harness(int(sys.argv[2]))
elif c == "mcp": mcp()
else: search(" ".join(sys.argv[2:]))
