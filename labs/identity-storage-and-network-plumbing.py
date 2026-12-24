import hashlib, hmac, os, sys

def lease(ttl, renew):
    key = os.urandom(32)                       # the issuer's secret, new each run
    def issue(now):
        exp = now + ttl
        return exp, hmac.new(key, str(exp).encode(), hashlib.sha256).hexdigest()[:8]
    exp, tok = issue(0)
    failures = 0
    for now in range(0, 100, 5):
        if renew and exp - now <= ttl // 3:
            exp, tok = issue(now)
        failures += now >= exp
    print(f"ttl={ttl} renew={renew}: failed calls {failures}/20")

def nat(connections_per_s, hold_s):
    ports = 64_000
    in_use = connections_per_s * hold_s
    print(f"{connections_per_s}/s held {hold_s}s needs {in_use:,} ports of {ports:,} -> {'OK' if in_use <= ports else 'EXHAUSTED'}")

if sys.argv[1] == "lease": lease(int(sys.argv[2]), sys.argv[3] == "renew")
else: nat(int(sys.argv[2]), int(sys.argv[3]))
