import random, sys

def reconcile(mode):
    nodes = {"n1": ["web-1", "web-2"], "n2": ["web-3"]}
    del nodes["n1"]                                  # a host dies
    if mode == "kubernetes":
        have = sum(map(len, nodes.values()))
        nodes["n2"] += [f"web-new-{i}" for i in range(3 - have)]
    print(f"{mode}: after losing n1, running = {sum(nodes.values(), [])}")

def place(mode):
    weights, gpu, syncs = 140, 80, 80          # GB, GB per GPU, layers
    if mode == "tensor":
        print(f"tensor x2: {weights/2:.0f} GB per GPU, {syncs} all-reduces per token, needs a fast link")
    else:
        print(f"pipeline x2: {weights/2:.0f} GB per GPU, 1 activation hop per token, stages wait on each other")

def quantize(bits):
    random.seed(0)
    w = [random.gauss(0, 1) for _ in range(10_000)] + [12.0]    # one outlier
    levels = 2 ** (bits - 1) - 1
    scale = max(map(abs, w)) / levels
    err = sum(abs(x - round(x / scale) * scale) for x in w) / len(w)
    print(f"{bits:>2} bits: 8B-parameter model = {8 * bits / 8:.0f} GB, mean error = {err:.4f}")

c = sys.argv[1]
if c == "reconcile": reconcile(sys.argv[2])
elif c == "place": place(sys.argv[2])
else: quantize(int(sys.argv[2]))
