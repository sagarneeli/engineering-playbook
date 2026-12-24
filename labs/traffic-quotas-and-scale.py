import random, sys

class Bucket:
    def __init__(self, rate, burst):
        self.rate, self.burst, self.level, self.t = rate, burst, burst, 0.0
    def take(self, now, n=1):
        self.level = min(self.burst, self.level + (now - self.t) * self.rate)
        self.t = now
        if self.level >= n:
            self.level -= n
            return True
        return False

def limit(llm_tokens):
    req, tok = Bucket(rate=10, burst=20), Bucket(rate=2000, burst=4000)
    result = {"ok": 0, "rejected: requests": 0, "rejected: tokens": 0}
    for i in range(100):               # 100 requests over 5 seconds
        now = i * 0.05
        if not req.take(now):
            result["rejected: requests"] += 1
        elif not tok.take(now, llm_tokens):
            result["rejected: tokens"] += 1
        else:
            result["ok"] += 1
    print(f"{llm_tokens} tokens per request: {result}")

def balance(algo):
    random.seed(2)
    busy = [[] for _ in range(4)]
    worst = 0
    for t in range(2000):
        busy = [[end for end in b if end > t] for b in busy]
        dur = 200 if random.random() < 0.1 else 5       # a few very long generations
        if algo == "round_robin":
            i = t % 4
        else:
            i = min(range(4), key=lambda k: len(busy[k]))
        busy[i].append(t + dur)
        worst = max(worst, len(busy[i]))
    print(f"{algo}: worst queue on one server = {worst}")

if sys.argv[1] == "limit": limit(int(sys.argv[2]))
else: balance(sys.argv[2])
