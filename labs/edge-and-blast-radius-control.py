import random, sys

def run(pops, drop_at):
    random.seed(3)
    capacity = 1_000_000          # CPU units per point of presence
    cost = {"nic": 1, "app": 50}  # cost to reject junk
    load, good = [0] * pops, [0] * pops
    for _ in range(100_000):
        p = random.randrange(pops)          # anycast: nearest site, spread here
        if random.random() < 0.95:          # attack packet
            load[p] += cost[drop_at]
        else:
            load[p] += 50
            good[p] += 1
    served = sum(g * min(1, capacity / l) for g, l in zip(good, load))
    print(f"pops={pops} drop_at={drop_at}: busiest site at {max(load)/capacity:.0%} of capacity, good traffic served {served/sum(good):.0%}")

run(int(sys.argv[1]), sys.argv[2])
