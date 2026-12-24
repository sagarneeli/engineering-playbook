import http.client, sys, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

def dns(ttl):
    cache, real = {}, lambda t: "10.0.0.1" if t < 50 else "10.0.0.2"   # failover at t=50
    stale = 0
    for t in range(0, 400, 1):
        ip, exp = cache.get("api", (None, -1))
        if t >= exp:
            ip = real(t)
            cache["api"] = (ip, t + ttl)
        stale += ip != real(t)
    print(f"ttl={ttl}s: clients sent {stale} of 400 requests to the dead address")

def query():
    class H(BaseHTTPRequestHandler):
        def do_QUERY(self):
            body = self.rfile.read(int(self.headers["content-length"]))
            self.send_response(200); self.end_headers()
            self.wfile.write(b"results for " + body)
        def log_message(self, *a): pass
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    c = http.client.HTTPConnection("127.0.0.1", srv.server_port)
    c.request("QUERY", "/search", body='{"q":"kafka","limit":5}', headers={"content-type": "application/json"})
    r = c.getresponse()
    print(r.status, r.read().decode())
    srv.shutdown()

def fanout():
    store, online = [], {"bob": [], "carol": []}
    def post(msg):
        store.append(msg)                       # persist first
        seq = len(store)
        for inbox in online.values():
            inbox.append((seq, msg))            # then push
    post("hi")
    gone = online.pop("carol")                  # carol disconnects
    post("deploy done")
    last = gone[-1][0]
    print("carol missed, fetched by cursor:", store[last:])
    print("bob received:", [m for _, m in online["bob"]])

c = sys.argv[1]
if c == "dns": dns(int(sys.argv[2]))
elif c == "query": query()
else: fanout()
