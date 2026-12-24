import json, os, resource, subprocess, sys, tempfile

SNIPPET = "import os; print('secret visible:', os.environ.get('API_KEY'))"

def env(mode):
    os.environ["API_KEY"] = "demo-not-a-real-key"
    kept = dict(os.environ) if mode == "shared" else {"PATH": os.environ["PATH"]}
    print(mode, "->", subprocess.run([sys.executable, "-c", SNIPPET], env=kept, capture_output=True, text=True).stdout.strip())

def limit():
    def cap():
        resource.setrlimit(resource.RLIMIT_CPU, (1, 1))
    p = subprocess.run([sys.executable, "-c", "while True: pass"], preexec_fn=cap)
    print("runaway loop ended by signal", -p.returncode)

def session():
    path = os.path.join(tempfile.gettempdir(), "agent.json")
    state = {"history": ["read ticket", "drafted fix"], "waiting_for": "approval"}
    json.dump(state, open(path, "w"))
    del state                                  # worker freed while a human thinks
    state = json.load(open(path))
    state["history"].append("approved, applied")
    print("resumed:", state["history"])
    os.remove(path)

c = sys.argv[1]
if c == "env": env(sys.argv[2])
elif c == "limit": limit()
else: session()
