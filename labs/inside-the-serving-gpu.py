import json, random, sys, urllib.request

def ollama(prompt, **options):
    body = json.dumps({"model": "qwen2.5:3b", "prompt": prompt, "stream": False, "options": options}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body, {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))

def kv(ctx):
    layers, kv_heads, head_dim, bytes_per = 32, 8, 128, 2      # a typical 8B model
    gb = 2 * layers * kv_heads * head_dim * bytes_per * ctx / 1e9
    print(f"context {ctx:>7,}: KV cache {gb:.2f} GB per sequence")

def paged(block):
    random.seed(1)
    total, max_len = 100_000, 4096
    lengths = [min(max_len, int(random.expovariate(1 / 400)) + 1) for _ in range(1000)]
    used = fits = real = 0
    for n in lengths:
        need = max_len if block == 0 else (n + block - 1) // block * block
        if used + need > total:
            break
        used += need; real += n; fits += 1
    label = "preallocate max" if block == 0 else f"blocks of {block}"
    print(f"{label:16}: {fits:3} sequences fit, {real/used:.0%} of reserved memory holds tokens")

def batch(size):
    memory_ms, per_item_ms = 20, 0.5      # read the weights once per step, then a bit per sequence
    step = memory_ms + per_item_ms * size
    print(f"batch {size:3}: {step:5.1f} ms per token for each user, {size/step*1000:6.0f} tokens/s total")

def real():
    r = ollama("Write two sentences about caching.", num_ctx=2048, num_predict=60, seed=1)
    print(f"generated {r['eval_count']} tokens at {r['eval_count']/(r['eval_duration']/1e9):.1f} tokens/s")

c = sys.argv[1]
if c == "kv": kv(int(sys.argv[2]))
elif c == "paged": paged(int(sys.argv[2]))
elif c == "batch": batch(int(sys.argv[2]))
else: real()
