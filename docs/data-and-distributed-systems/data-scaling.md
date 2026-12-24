# Data Scaling

## Replication vs sharding

- **Source:** [Sharding vs Replication: Know the Difference!](https://www.youtube.com/shorts/1_xLXicErn0)
- **Source Claims:** Replicas copy data and scale reads and failover; all writes still hit the primary. Shards split data and scale writes and size. Ask whether load is reads or writes; avoid sharding while caching and replicas work; in production each shard has replicas.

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
