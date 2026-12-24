# Distributed Data and Load

## Before you start

Basics: [databases](../foundations/databases.md) and [networking](../foundations/networking.md).

A **distributed system** is several machines cooperating over a network that can be slow or break.

| Term | Plain meaning |
|---|---|
| Hash and modulo | Turn a key into a number, then take the remainder to choose a server |
| Hash ring | The same numbers arranged in a circle |
| Virtual node | One server appearing at many points on the ring |
| Network partition | Machines that are up but cannot reach each other |
| Consistency (in CAP) | Everyone sees the same latest value |
| Availability (in CAP) | Every request gets an answer |
| Connection pool | A set of open connections reused by the app |
| PgBouncer | A go-between that shares a few real Postgres connections among many clients |
| Idle in transaction | A session holding a transaction open while doing nothing |
| Rate limit | A cap on requests per unit of time |
| Retry storm | Failures causing retries that cause more failures |


## Consistent hashing

- **Source:** [Consistent Hashing Explained](https://www.youtube.com/shorts/AIuZExZFHNU)
- **Source Claims:** With id mod N, adding a shard moves almost all data. On a hash ring, a key belongs to the first shard clockwise, so a new shard takes only one arc.

### Start here

To spread keys over N servers the obvious rule is `hash(key) mod N`. Change N from 4 to 5 and about 80% of keys now map elsewhere, which empties a cache or triggers a huge migration.

A **hash ring** places servers and keys on a circle. A key belongs to the next server clockwise.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  A(("Server A")) --> B(("Server B")) --> C(("Server C")) --> A
  N["new Server D joins between B and C"] -.->|"takes only keys between B and D"| C
```

| Change | mod N | Ring |
|---|---|---|
| Add 1 server to 4 | About 80% move | About 20% move |
| Lose 1 server | Most move | Only its keys move |

With one point per server the arcs are very uneven. Giving each server many **virtual points** averages them out.

### Going deeper

**Under-the-Hood Mechanics**

- With random placement, a new node takes about 1/N of keys. Virtual nodes (many points per server) even out load; the Short omits them.
- Alternatives: rendezvous hashing, and fixed hash slots as in Redis Cluster.

**AI / Applied AI Production Mapping**

- Route sessions to model replicas by prefix hash so KV cache is reused; bound the load so a popular prefix does not pin one replica.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  K1["① hash key to ring position"]
  W["② walk clockwise"]
  N["③ first node owns it"]
  ADD["④ add node: one arc moves"]
  H["few points: uneven load"]
  K1 --> W --> N
  ADD --> N
  N -.-> H
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class W,ADD ctrl
  class K1,N data
  class H err
```

**Production Config / Debugging**
```python
import bisect, hashlib
h = lambda s: int(hashlib.md5(s.encode()).hexdigest(), 16)
ring = sorted((h(f"{n}#{v}"), n) for n in ["a","b","c"] for v in range(100))
def owner(k): return ring[bisect.bisect(ring, (h(k), "")) % len(ring)][1]
```

**Staff-Level Trade-Offs and Pitfalls**

- Moving fewer keys still needs a migration plan and dual reads.

## CAP theorem

- **Source:** [What is CAP Theorem in System Design?](https://www.youtube.com/shorts/HTaKhMv_ZYU)
- **Source Claims:** Partitions are not optional, so during one you choose: keep answering and risk divergence (likes), or refuse until agreement (balances).

### Start here

Two copies of data in two places. The link between them breaks. A request arrives at one side. It can **answer** with what it has, or **wait** until it can confirm. It cannot do both.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  P["network partition"] --> Q{"what is this data?"}
  Q -->|"likes, view counts"| AP["answer now, merge later"]
  Q -->|"balance, last seat"| CP["refuse until the sides agree"]
```

| Data | If two sides diverge | Choose |
|---|---|---|
| Like count | Briefly wrong number | Availability |
| Shopping cart | Merge items | Availability |
| Account balance | Money spent twice | Consistency |

The choice is per operation, not per company. When there is no partition you still trade: waiting for distant copies to confirm adds latency.

### Going deeper

**Under-the-Hood Mechanics**

- CAP speaks only about partitions; latency against consistency in normal operation is the other daily trade (PACELC).
- Quorums with R + W > N overlap reads and writes, but need more care than that for linearizability.

**AI / Applied AI Production Mapping**

- Usage counters and conversation history can be eventually consistent; spend limits and permission revocation usually should not be.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  P["① network partition"]
  Q["② which data?"]
  AP["③ likes: answer, reconcile later"]
  CP["③ money: refuse until agreed"]
  P --> Q
  Q --> AP
  Q --> CP
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class Q ctrl
  class AP,CP data
  class P err
```

**Production Config / Debugging**
```sql
-- Postgres: wait for a standby before acknowledging
ALTER SYSTEM SET synchronous_standby_names = 'ANY 1 (r1, r2)';
SET synchronous_commit = 'remote_apply';
```

**Staff-Level Trade-Offs and Pitfalls**

- Choose per operation, not per system.

## Postgres connection exhaustion

- **Source:** [Postgres Hit the Connection Limit. Now What?](https://www.youtube.com/shorts/-C_EKxhwYew)
- **Source Claims:** Each connection is a process, so raising the limit is not the first fix. Autoscaling plus pools growing to 20 can exceed 200. pg_stat_activity showed sessions idle in transaction while waiting on a payment provider. Kill them, set the timeout, never hold a connection across a slow call, and add PgBouncer.

### Start here

Postgres starts a **process per connection**, so connections are costly and capped. The usual failure is not too much query work but connections held while doing nothing.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant A as App
  participant DB as Postgres
  participant P as Payment provider
  A->>DB: ① BEGIN and update order
  A->>P: ② charge card, slow today
  Note over DB: connection held, idle in transaction
  P-->>A: ③ reply after many seconds
  A->>DB: ④ COMMIT
```

**Arithmetic.** 20 connections held 5 ms each can serve 4,000 requests a second. Held 2 s each, only 10. Meanwhile 10 app copies × 20 connections = 200.

**Fix order:** move the slow call outside the transaction, set `idle_in_transaction_session_timeout`, then add a pooler such as PgBouncer. Raising the limit only hides it.

### Going deeper

**Under-the-Hood Mechanics**

- Total demand is replicas x max pool; size it against the autoscaler maximum.
- PgBouncer transaction mode breaks session state such as session-level SET and advisory locks.

**AI / Applied AI Production Mapping**

- The same bug is holding a transaction open during an LLM call, which lasts far longer than a payment call.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  APP["① replicas x pool size"]
  BO["② PgBouncer queue"]
  DB["③ few real connections"]
  BAD["idle in transaction during slow call"]
  APP --> BO --> DB
  APP -.-> BAD -.-> DB
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class BO ctrl
  class APP,DB data
  class BAD err
```

**Production Config / Debugging**
```sql
SELECT state, count(*), max(now()-xact_start) FROM pg_stat_activity GROUP BY state;
ALTER SYSTEM SET idle_in_transaction_session_timeout = '10s';
SELECT pg_reload_conf();
```

**Staff-Level Trade-Offs and Pitfalls**

- A queue in the pooler still needs a timeout so requests fail fast.

## Retry storms against a fixed-rate dependency

- **Source:** [System Design: Defeating the SMS Retry Storm](https://www.youtube.com/shorts/awU76_QDa34)
- **Source Claims:** The provider takes about 100 texts per second. After an outage, 1,000 per second arrive. Rejecting makes users tap again (toward 5,000); queueing delivers codes too late. The Short leaves a third option open: collapsing duplicate requests.

### Start here

A dependency has a fixed ceiling. After an outage, demand returns all at once, and every failure creates another attempt.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  U["① users tap send"] --> Q["② 1,000 per second"] --> P["③ provider takes 100"]
  P -->|"④ failures"| R["⑤ users tap again"]
  R --> Q
```

| Response | Outcome |
|---|---|
| Retry immediately | Load multiplies |
| Queue everything | Codes arrive after they expire |
| One pending send per number | Repeated taps cost nothing |
| Backoff with jitter | Retries spread out |
| Reject early with a wait time | User knows what to do |

Combine them: deduplicate, keep a short queue that drops expired items, and disable the resend button for a while. A queue is only useful if the item is still wanted when it is processed.

### Going deeper

**Under-the-Hood Mechanics**

- A workable design (mine): dedupe per phone, admit at the provider rate, drop queued items older than their usefulness, and tell clients when to retry with jitter.

**AI / Applied AI Production Mapping**

- LLM APIs have the same shape: fixed token-per-minute limits, expensive retries and users who resubmit.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  U["① requests"]
  D["② dedupe per phone"]
  Q["③ queue with deadline"]
  L["④ rate limiter 100 per second"]
  P["⑤ SMS provider"]
  X["expired or full: 429 with Retry-After"]
  U --> D --> Q --> L --> P
  Q -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class D,L ctrl
  class U,Q,P data
  class X err
```

**Production Config / Debugging**
```python
delay = random.uniform(0, min(cap, base * 2 ** attempt))   # full jitter
if not redis.set(f"otp:pending:{phone}", 1, nx=True, ex=60):
    return "already sent, check your phone"
```

**Staff-Level Trade-Offs and Pitfalls**

- Retry at one layer only; retries multiply across layers.

## Quiz

1. You add one replica and prefix-cache hit rate collapses. Why, and fix?
2. During a partition between regions, what do you do with API spend limits?
3. The provider recovers from an outage and immediately falls over again. What is happening?

??? success "Answer key (try the quiz first)"

    1. Modulo routing remapped most sessions. Use consistent hashing with bounded load.
    2. Fail closed or grant each region a small pre-allocated budget, which bounds overspend. Full availability with a shared limit permits double spend.
    3. A backlog plus synchronised retries. Admit gradually, add jitter, drop expired work.

## Hands-on lab

**Goal:** Measure key movement under consistent hashing, feel the CP versus AP choice, exhaust a connection pool, and cause a retry storm.

**Needs:** Python 3.10+, nothing to install. **Time:** about 45 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28 where used; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/distributed-data-and-load.py`. Read it before running and predict the output.

```python
--8<-- "distributed-data-and-load.py"
```

### 2. Run the experiments

#### Experiment 1

**Consistent hashing, one point per node.** Load is very uneven.

```bash
python3 labs/distributed-data-and-load.py ring 1
```

```text
vnodes=1: moved 9% (modulo hashing moves 79%), load [5263, 2889, 4023, 6056, 1769]
```

#### Experiment 2

**Virtual nodes.** About a fifth of keys move when adding the fifth node, and load evens out.

```bash
python3 labs/distributed-data-and-load.py ring 200
```

```text
vnodes=200: moved 20% (modulo hashing moves 79%), load [3812, 3695, 4285, 4225, 3983]
```

#### Experiment 3

**AP during a partition.** Both sides accept.

```bash
python3 labs/distributed-data-and-load.py cap ap
```

```text
A: accepted withdraw(80)
B: accepted withdraw(80)
after healing: withdrawn 160 from an account holding 100
```

#### Experiment 4

**CP during a partition.** Both sides refuse.

```bash
python3 labs/distributed-data-and-load.py cap cp
```

```text
A: refuse withdraw(80), cannot reach the other side
B: refuse withdraw(80), cannot reach the other side
after healing: withdrawn 0 from an account holding 100
```

#### Experiment 5

**Pool, fast queries.**

```bash
python3 labs/distributed-data-and-load.py pool 500 20 5
```

```text
20 connections held 5 ms each = 4,000 req/s ceiling; 500 arriving at once: last one waits 0.12 s
```

#### Experiment 6

**Pool, slow call inside a transaction.** Same pool, far lower ceiling.

```bash
python3 labs/distributed-data-and-load.py pool 500 20 2000
```

```text
20 connections held 2000 ms each = 10 req/s ceiling; 500 arriving at once: last one waits 50.00 s
```

#### Experiment 7

**Retry storm.** Count the wasted attempts.

```bash
python3 labs/distributed-data-and-load.py retry immediate
```

```text
immediate: 500 users served in 5s using 1500 attempts
```

#### Experiment 8

**Exponential backoff with jitter.** Far fewer attempts; compare the total time too.

```bash
python3 labs/distributed-data-and-load.py retry backoff
```

```text
backoff: 500 users served in 11s using 1128 attempts
```

### 3. Change it yourself

- Remove the jitter from backoff (use `min(2 ** n, 16)` exactly). What happens to the waves?
- In CP mode, let a side that holds a majority of three replicas accept writes.
- Add a client-side rate limiter of 100 per second to `retry` and compare attempts.

### 4. Explain it back

1. Why does modulo hashing move most keys?
2. Which of your own features could accept AP behaviour?
3. Why can raising `max_connections` make things worse?

### Try it on real tools (optional)

Needs Docker.

```bash
docker run -d --name lab-pg -e POSTGRES_HOST_AUTH_METHOD=trust postgres:16 -c max_connections=10
until docker exec lab-pg pg_isready -h 127.0.0.1 -q; do sleep 1; done
docker exec lab-pg sh -c 'for i in $(seq 1 15); do psql -U postgres -qc "select pg_sleep(3)" >/dev/null & done; wait'
docker rm -fv lab-pg
```

Some clients are refused for too many connections.
