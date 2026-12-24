import json, random, sys, urllib.request

def ollama(prompt, **options):
    body = json.dumps({"model": "qwen2.5:3b", "prompt": prompt, "stream": False, "options": options}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body, {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))

def autoscale(signal):
    replicas, queue, worst = 1, 0, 0
    pending = []
    for t in range(120):
        arrive = 5 if t < 20 else 30
        replicas += sum(1 for p in pending if p == t)
        capacity = replicas * 10
        queue = max(0, queue + arrive - capacity)
        gpu_busy = 1.0 if queue or arrive >= capacity else arrive / capacity
        if t % 10 == 0:
            want = replicas
            if signal == "gpu" and gpu_busy > 0.8: want = replicas + 1
            if signal == "queue" and queue > 0: want = replicas + min(4, queue // 100 + 1)
            pending += [t + 15] * (want - replicas - sum(p > t for p in pending))   # 15s to load a model
        worst = max(worst, queue)
    print(f"scale on {signal}: peak queue={worst}, final queue={queue}, replicas={replicas}")

def speculate(accept):
    random.seed(1)
    k, passes, tokens = 4, 0, 0
    while tokens < 1000:
        passes += 1
        for _ in range(k):
            if random.random() > accept: break
            tokens += 1
        tokens += 1                         # the large model always adds one
    print(f"acceptance {accept:.0%}: {tokens/passes:.2f} tokens per large-model pass")

def cache():
    system = "You are a support bot. " + "Policy: refunds need a receipt and manager approval. " * 150
    for label, prompt in [("first call", system + "Q: hours?"), ("same prefix", system + "Q: refunds?"), ("changed prefix", "Time 12:01. " + system + "Q: refunds?")]:
        r = ollama(prompt, num_ctx=8192, num_predict=5, temperature=0)
        print(f"{label:15} prompt processing {r['prompt_eval_duration']/1e9:6.2f}s")

c = sys.argv[1]
if c == "autoscale": autoscale(sys.argv[2])
elif c == "speculate": speculate(float(sys.argv[2]))
else: cache()
