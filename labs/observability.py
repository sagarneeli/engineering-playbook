import sys, time, uuid

spans = []

def call(name, headers, ms, children=(), drop=None):
    trace = headers.get("trace") or uuid.uuid4().hex[:6]
    sid, t = uuid.uuid4().hex[:4], time.perf_counter()
    time.sleep(ms / 1000)
    for child in children:
        out = {} if child[0] == drop else {"trace": trace, "parent": sid}
        call(child[0], out, *child[1:], drop=drop)
    spans.append((trace, sid, headers.get("parent"), name, (time.perf_counter() - t) * 1000))

def show():
    for trace in dict.fromkeys(s[0] for s in reversed(spans)):
        print("trace", trace)
        def walk(parent, depth):
            for tr, sid, par, name, ms in spans:
                if tr == trace and par == parent:
                    print(f"  {'  ' * depth}{name:<10}{ms:6.0f} ms")
                    walk(sid, depth + 1)
        walk(None, 0)

drop = sys.argv[1] if len(sys.argv) > 1 else None
call("gateway", {}, 5, [("auth", 10), ("retriever", 20, [("vectordb", 120)]), ("llm", 80)], drop=drop)
show()
