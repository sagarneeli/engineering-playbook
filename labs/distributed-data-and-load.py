import bisect, hashlib, random, sys

def h(s):
    return int(hashlib.md5(s.encode()).hexdigest(), 16)

def ring(vnodes):
    keys = [f"k{i}" for i in range(20_000)]
    def owners(nodes):
        points = sorted((h(f"{n}-{v}"), n) for n in nodes for v in range(vnodes))
        hs = [p for p, _ in points]
        return {k: points[bisect.bisect(hs, h(k)) % len(points)][1] for k in keys}
    a, b = owners("ABCD"), owners("ABCDE")
    moved = sum(a[k] != b[k] for k in keys) / len(keys)
    modulo = sum(h(k) % 4 != h(k) % 5 for k in keys) / len(keys)
    loads = [list(b.values()).count(n) for n in "ABCDE"]
    print(f"vnodes={vnodes}: moved {moved:.0%} (modulo hashing moves {modulo:.0%}), load {loads}")

def cap(mode):
    a, b = {"balance": 100}, {"balance": 100}      # two replicas, partitioned
    for name, node in (("A", a), ("B", b)):
        if mode == "cp":
            print(f"{name}: refuse withdraw(80), cannot reach the other side")
        elif node["balance"] >= 80:
            node["balance"] -= 80
            print(f"{name}: accepted withdraw(80)")
    spent = (100 - a["balance"]) + (100 - b["balance"])
    print(f"after healing: withdrawn {spent} from an account holding 100")

def pool(clients, max_conns, hold_ms):
    rps = max_conns / (hold_ms / 1000)
    print(f"{max_conns} connections held {hold_ms} ms each = {rps:,.0f} req/s ceiling; "
          f"{clients} arriving at once: last one waits {clients/rps:.2f} s")

def retry(strategy):
    random.seed(7)
    cap_per_s, queue, done, attempts = 100, [0.0] * 500, 0, 0   # 500 users at t=0
    tries = {}
    for second in range(30):
        due = [t for t in queue if t < second + 1]
        queue = [t for t in queue if t >= second + 1]
        attempts += len(due)
        served = min(cap_per_s, len(due))
        done += served
        for i, _ in enumerate(due[served:]):
            n = tries.get(i, 0) + 1
            tries[i] = n
            if strategy == "immediate":
                queue.append(second + 1)
            else:
                queue.append(second + 1 + random.uniform(0, min(2 ** n, 16)))
        if done >= 500:
            break
    print(f"{strategy}: 500 users served in {second+1}s using {attempts} attempts")

c = sys.argv[1]
if c == "ring": ring(int(sys.argv[2]))
elif c == "cap": cap(sys.argv[2])
elif c == "pool": pool(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
else: retry(sys.argv[2])
