import json, os, subprocess, sys, threading, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

def tool():
    return {"user": os.environ.get("USER_ROLE", "nobody"), "can_read_secret": "API_SECRET" in os.environ}

def stdio():
    out = subprocess.run([sys.executable, __file__, "child"], capture_output=True, text=True,
                         env={**os.environ, "API_SECRET": "demo", "USER_ROLE": "you"})
    print("stdio child sees:", out.stdout.strip())

def http(token):
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            ok = self.headers.get("authorization") == "Bearer lab-token"
            self.send_response(200 if ok else 401); self.end_headers()
            if ok: self.wfile.write(json.dumps({"user": "from-token", "can_read_secret": False}).encode())
        def log_message(self, *a): pass
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    req = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/mcp", b"{}", {"authorization": f"Bearer {token}"})
    try:
        print("http server answers:", urllib.request.urlopen(req).read().decode())
    except urllib.error.HTTPError as e:
        print("http server answers:", e.code, e.reason)
    srv.shutdown()

c = sys.argv[1]
if c == "child": print(json.dumps(tool()))
elif c == "stdio": stdio()
else: http(sys.argv[2])
