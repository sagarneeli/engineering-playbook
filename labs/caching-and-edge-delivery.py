import sys, threading, time

origin_calls = 0

def origin(key):
    global origin_calls
    origin_calls += 1
    time.sleep(0.2)
    return f"body of {key}"

def stampede(mode):
    cache, lock = {}, threading.Lock()
    def get(key):
        if key in cache:
            return cache[key]
        if mode == "coalesce":
            with lock:
                if key not in cache:
                    cache[key] = origin(key)
        else:
            cache[key] = origin(key)
        return cache[key]
    if mode == "push":
        cache["/release.zip"] = origin("/release.zip")
    ts = [threading.Thread(target=get, args=("/release.zip",)) for _ in range(100)]
    t = time.perf_counter()
    for x in ts: x.start()
    for x in ts: x.join()
    print(f"{mode}: 100 requests, origin calls={origin_calls}, wall={time.perf_counter()-t:.1f}s")

def semantic(threshold):
    words = lambda s: set(s.lower().split())
    cached = ("how do i delete my account", "Go to Settings, then Delete account.")
    for q in ["how do i delete my account", "how can i delete my account", "how do i delete my invoice"]:
        a, b = words(q), words(cached[0])
        score = len(a & b) / len(a | b)
        print(f"{score:.2f} {'HIT ' if score >= threshold else 'MISS'} {q}")

c = sys.argv[1]
if c == "semantic": semantic(float(sys.argv[2]))
else: stampede(c)
