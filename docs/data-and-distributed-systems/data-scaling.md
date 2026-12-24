# Data Scaling

## Before you start

Basics: [databases](../foundations/databases.md).

**Scaling** means handling more load. *Vertical* scaling is a bigger machine; *horizontal* is more machines, which is what this page is about.

| Term | Plain meaning |
|---|---|
| Replica and primary | A copy that serves reads, and the one that takes writes |
| Replication lag | How far a copy is behind |
| Shard and shard key | A slice of the data, and the value that decides which slice |
| Cross-shard query | One that must ask several shards |
| Rebalancing | Moving data when shards are added |
| Hot key | One value receiving far more traffic than others |
| Salting | Adding a suffix so one key becomes several |


## Replication vs sharding

- **Source:** [Sharding vs Replication: Know the Difference!](https://www.youtube.com/shorts/1_xLXicErn0)
- **Source Claims:** Replicas copy data and scale reads and failover; all writes still hit the primary. Shards split data and scale writes and size. Ask whether load is reads or writes; avoid sharding while caching and replicas work; in production each shard has replicas.

### Start here

One database server has limits. Two techniques push past them, and they solve **different** problems.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  subgraph R["Replication: copies"]
    direction LR
    P["primary: all writes"] --> R1["replica: reads"]
    P --> R2["replica: reads"]
  end
  subgraph S["Sharding: pieces"]
    direction LR
    RT["router by key"] --> S1["users A to H"]
    RT --> S2["users I to P"]
    RT --> S3["users Q to Z"]
  end
```

| | Replicas | Shards |
|---|---|---|
| Scales | Reads | Reads and writes |
| Holds | Full data each | A part each |
| New difficulty | Stale reads from lag | Cross-shard queries, rebalancing |

**Order of steps:** indexes and query fixes, a bigger machine, a cache, read replicas, then sharding. Sharding is hardest to undo, and the choice of shard key decides how painful it is.

### Going deeper

**Under-the-Hood Mechanics**

- Async replication loses recent writes on failover and lags; sharding costs cross-shard joins, transactions and resharding.

**AI / Applied AI Production Mapping**

- Conversation stores shard well by conversation or tenant ID. Vector indexes shard by partition, and every query may fan out to all shards, so tail latency grows.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  W["① writes"]
  R["② reads"]
  RT["③ router by shard key"]
  P0["④ shard 0 primary and replicas"]
  P1["④ shard 1 primary and replicas"]
  L["replica lag: stale read"]
  W --> RT
  R --> RT
  RT --> P0
  RT --> P1
  P0 -.-> L
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class RT ctrl
  class W,R,P0,P1 data
  class L err
```

**Production Config / Debugging**
```sql
SELECT application_name, pg_wal_lsn_diff(sent_lsn, replay_lsn) AS lag_bytes FROM pg_stat_replication;
```

**Staff-Level Trade-Offs and Pitfalls**

- The shard key is very expensive to change. Choose it from query patterns.

## Hot keys and the celebrity problem

- **Source:** [The Celebrity Problem in Database Sharding](https://www.youtube.com/shorts/IwnefaLZhGs)
- **Source Claims:** One very popular user makes one shard hot. Combine: a dedicated shard by routing rule, a cache for reads, and salting the key into several (500-1 to 500-10) for writes, reading all and summing. Salt only hot keys.

### Start here

Sharding assumes load spreads evenly. A celebrity account breaks that: all their traffic has one key, so one shard takes it while others idle.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  W["① like for post 500"] --> S["② add random suffix 1 to 10"]
  S --> K["③ 500-1, 500-2 ... on different shards"]
  Rd["④ read count"] --> A["⑤ read all 10 and add"]
  K --> A --> C["⑥ cache the total"]
```

| Remedy | Helps | Costs |
|---|---|---|
| Cache | Read heat | Staleness |
| Salting | Write heat | Reads fan out |
| Dedicated shard | Isolation | Special routing rule |

**Worked example.** 100,000 likes per second on one key, split in 10, is 10,000 per shard. A read now touches 10 keys, so cache the sum. Salting every key would make all reads ten times dearer to protect against a few.

### Going deeper

**Under-the-Hood Mechanics**

- Salting trades write spread for read fan-out; you need hot-key detection and a way to tell readers which keys are salted.

**AI / Applied AI Production Mapping**

- The LLM versions are one tenant dominating a replica, and one very popular shared prefix pinning all traffic to one server. Replicate the hot prefix.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  L["① likes on hot user"]
  S["② pick salt 1 to 10"]
  A["③ spread across shards"]
  RD["④ read sums all salts"]
  H["unsalted: one shard saturates"]
  L --> S --> A --> RD
  L -.-> H
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class S ctrl
  class L,A,RD data
  class H err
```

**Production Config / Debugging**
```python
import random
def like(post):  redis.incr(f"likes:{post}:{random.randrange(10)}")
def count(post): return sum(int(redis.get(f"likes:{post}:{i}") or 0) for i in range(10))
# on a Redis cluster, do not wrap these keys in a shared {hash tag}
```

**Staff-Level Trade-Offs and Pitfalls**

- Counters can be eventually consistent; per-user uniqueness cannot rely on a randomly salted key.

## Quiz

1. Write CPU on the primary is 90%. A colleague proposes three more replicas. Respond.
2. After salting likes, users can like a post twice. Why?
3. One enterprise tenant is 60% of vector search traffic. Design the isolation.

??? success "Answer key (try the quiz first)"

    1. Replicas do not absorb writes. Profile, batch and remove unused indexes first, then partition or shard.
    2. Each like can land on a different salt, so a per-salt uniqueness check misses it. Derive the salt from the liker's ID or keep a separate uniqueness constraint.
    3. Dedicated shards or index for that tenant with replicas and quotas. Adding shards for everyone does not isolate the hot one.

## Hands-on lab

**Goal:** See what replication and sharding each fix, and why one hot key defeats sharding.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). 

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/data-scaling.py`. Read it before running and predict the output.

```python
--8<-- "data-scaling.py"
```

### 2. Run the experiments

#### Experiment 1

**Replication, read-heavy.** Four replicas, 5% writes.

```bash
python3 labs/data-scaling.py capacity 4 1 0.05
```

```text
replicas=4 shards=1 writes=5%: max about 34,783 req/s
```

#### Experiment 2

**Replication, write-heavy.** Same replicas, 50% writes: replicas barely help.

```bash
python3 labs/data-scaling.py capacity 4 1 0.5
```

```text
replicas=4 shards=1 writes=50%: max about 16,000 req/s
```

#### Experiment 3

**Sharding.** Four shards split the writes too (assuming even keys).

```bash
python3 labs/data-scaling.py capacity 1 4 0.5
```

```text
replicas=1 shards=4 writes=50%: max about 40,000 req/s
```

#### Experiment 4

**Even keys.** Load is balanced.

```bash
python3 labs/data-scaling.py load 4 0 1
```

```text
shards=4 hot=0% splits=1  per shard=[25112, 24818, 25297, 24773]  max/avg=1.01
```

#### Experiment 5

**Celebrity key.** 40% of traffic on one key lands on one shard.

```bash
python3 labs/data-scaling.py load 4 0.4 1
```

```text
shards=4 hot=40% splits=1  per shard=[55109, 14952, 15009, 14930]  max/avg=2.20
```

#### Experiment 6

**Key splitting.** The hot key becomes 16 sub-keys. Better, and reads now have to gather from all of them.

```bash
python3 labs/data-scaling.py load 4 0.4 16
```

```text
shards=4 hot=40% splits=16  per shard=[27573, 19945, 22651, 29831]  max/avg=1.19
```

### 3. Change it yourself

- Find the smallest `splits` that gets max/avg below 1.2.
- Add shards (8, 16) with `splits=1`. Does the hot shard improve?
- Model a cache in front of the hot key that absorbs 90% of its reads.

### 4. Explain it back

1. Why do replicas not add write capacity?
2. What does splitting a key cost on the read path?
3. How would you detect a hot key in production?
