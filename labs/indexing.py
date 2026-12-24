import hashlib, math, re, sys

DOC = ("Restarting the API. Drain traffic first. Then restart one pod at a time. "
       "Rotating keys. Create the new key. Deploy it. Revoke the old key last. "
       "Database failover. Promote the replica. Point the app at it.")

def chunks(mode):
    if mode == "fixed":
        return [DOC[i:i + 60] for i in range(0, len(DOC), 60)]
    return re.split(r"(?=Rotating keys|Database failover)", DOC)

def embed(text, dim):
    v = [0.0] * dim
    for w in re.findall(r"[a-z]+", text.lower()):
        v[int(hashlib.md5(w.rstrip("s").encode()).hexdigest(), 16) % dim] += 1
    norm = math.sqrt(sum(x * x for x in v)) or 1
    return [x / norm for x in v]

def search(mode, dim):
    q = embed("how do I revoke the old key", dim)
    scored = sorted(((sum(a * b for a, b in zip(q, embed(c, dim))), c) for c in chunks(mode)), reverse=True)
    print(f"{mode}, {dim} dims: top chunk ({scored[0][0]:.2f}): {scored[0][1]!r}")
    print(f"  storage for 10M chunks: {10_000_000 * dim * 4 / 1e9:.2f} GB as float32")

search(sys.argv[1], int(sys.argv[2]))
