import json, math, sys

def distill(temp):
    logits = {"cat": 6.0, "dog": 4.0, "car": -2.0}
    z = sum(math.exp(v / temp) for v in logits.values())
    print(f"T={temp}: " + "  ".join(f"{k}={math.exp(v/temp)/z:.3f}" for k, v in logits.items()))

def codemode(mode):
    events = [{"id": i, "title": f"standup {i}", "attendees": ["a@x.io"] * 10, "created": True} for i in range(31)]
    seen = events if mode == "direct" else {"created": sum(e["created"] for e in events), "failed": 0}
    print(f"{mode}: about {len(json.dumps(seen)) // 4} tokens of results enter the model context")

def shadow():
    old = lambda cents: round(cents * 1.075 + 1e-9)        # existing path
    new = lambda cents: int(cents * 1.075)                 # rewrite: truncates
    bad = [c for c in range(1, 1001) if old(c) != new(c)]
    print(f"{len(bad)} of 1000 mirrored requests differ; first: input={bad[0]} old={old(bad[0])} new={new(bad[0])}")

c = sys.argv[1]
if c == "distill": distill(float(sys.argv[2]))
elif c == "codemode": codemode(sys.argv[2])
else: shadow()
