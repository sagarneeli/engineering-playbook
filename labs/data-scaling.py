import collections, hashlib, random, sys

def shard(key, n):
    return int(hashlib.md5(key.encode()).hexdigest(), 16) % n

def load(shards, hot_share, splits=1):
    random.seed(1)
    hits = collections.Counter()
    for _ in range(100_000):
        if random.random() < hot_share:
            key = f"celebrity#{random.randrange(splits)}"
        else:
            key = f"user{random.randrange(50_000)}"
        hits[shard(key, shards)] += 1
    per = [hits[i] for i in range(shards)]
    print(f"shards={shards} hot={hot_share:.0%} splits={splits}  per shard={per}  max/avg={max(per)/(sum(per)/shards):.2f}")

def capacity(replicas, shards, write_share):
    node = 10_000  # requests/s one node can do
    # every replica applies every write; only reads spread across replicas
    per_shard = node / ((1 - write_share) / replicas + write_share)
    print(f"replicas={replicas} shards={shards} writes={write_share:.0%}: max about {per_shard*shards:,.0f} req/s")

if sys.argv[1] == "load":
    load(int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]))
else:
    capacity(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]))
