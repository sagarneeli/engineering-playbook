# Traffic, Quotas and Scale

## Before you start

Basics: [networking](../foundations/networking.md) and [language models](../foundations/language-models.md).

| Term | Plain meaning |
|---|---|
| Rate limit and quota | A cap on speed, and a cap on total |
| Window | The time span a limit counts over; *rolling* means it moves with you |
| Token bucket | A counter that refills steadily; each request spends from it |
| 429 | The HTTP status for "too many requests" |
| Load shedding | Refusing some work to protect the rest |
| Reverse proxy | A server in front of yours that receives requests first |
| Health check | A test of whether a server is working, sent on a timer (active) or judged from real traffic (passive) |
| Static content | Files served as they are |


## Layered rate limits

- **Source:** [Why Claude Uses 3 Different Rate Limits?](https://www.youtube.com/shorts/uWzX8Jc9tO8)
- **Source Claims:** Per the Short: per-minute API limits stop bursts from scripts, a rolling 5-hour window stops one user compressing a week into a peak, and a 7-day limit stops steady round-the-clock use or account sharing. Per-user window start times spread resets.

### Start here

One limit cannot stop every kind of overuse. A burst, a heavy afternoon and nonstop use all look different, so each gets its own window.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  R["① request"] --> A{"② per minute?"} --> B{"③ 5 hour window?"} --> C{"④ 7 days?"} --> OK["⑤ serve"]
  A -->|"over"| X["429 with retry time"]
  B -->|"over"| X
  C -->|"over"| X
```

| Algorithm | Behaviour |
|---|---|
| Token bucket | Allows short bursts, steady average |
| Fixed window | Simple, double burst at the boundary |
| Sliding window | Smoother, more bookkeeping |

For models, count **tokens** as well as requests: one huge request can cost more than hundreds of small ones. Starting each user's window at their first use avoids everyone resetting at once.

### Going deeper

**Under-the-Hood Mechanics**

- Each window catches an abuse shape the others cannot. Token bucket gives burst plus refill; sliding windows avoid boundary spikes of fixed windows.

**AI / Applied AI Production Mapping**

- Meter tokens and estimated GPU cost, not requests. Reserve on admission, reconcile after generation.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  R["① request with token estimate"]
  A["② per minute bucket"]
  B["③ rolling hours"]
  C1["④ weekly"]
  M["⑤ model"]
  X["429 with reset time"]
  R --> A --> B --> C1 --> M
  A -.-> X
  B -.-> X
  C1 -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class A,B,C1 ctrl
  class R,M data
  class X err
```

**Production Config / Debugging**
```lua
-- atomic token bucket in Redis
local t = redis.call('TIME'); local now = t[1] + t[2]/1e6
local b = redis.call('HMGET', KEYS[1], 'tok', 'ts')
local cap, rate, cost = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
local tok = math.min(cap, (tonumber(b[1]) or cap) + (now - (tonumber(b[2]) or now))*rate)
if tok < cost then return 0 end
redis.call('HSET', KEYS[1], 'tok', tok - cost, 'ts', now); redis.call('EXPIRE', KEYS[1], math.ceil(cap/rate))
return 1
```

**Staff-Level Trade-Offs and Pitfalls**

- Decide fail-open or fail-closed when the limiter store is down.

## Serving a very large chat product

- **Source:** [How ChatGPT Handles 900 Million Users](https://www.youtube.com/shorts/fVLmyuCEEy8)
- **Source Claims:** As reported by the Short: a global router picks a region by location, capacity and hardware; app servers check auth and limits; one Postgres primary with about 50 read replicas; cache with a per-key lock on miss; an inference scheduler weighing cluster load, conversation length and where prior computation lives; batching, multi-GPU and streaming; limits at four layers.

### Start here

A chat request is unusual: it is short to receive and long to answer, and the expensive part needs scarce GPUs.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  U["① user"] --> GR["② global router picks region"] --> APP["③ app servers: login, limits"]
  APP --> C["cache"] --> DB["Postgres primary and replicas"]
  APP --> SCH["④ inference scheduler"] --> GPU["⑤ GPU pool, batched"] --> ST["⑥ stream tokens back"]
```

| Pressure | Technique |
|---|---|
| Database reads | Replicas and cache |
| Many misses on one key | Lock so one request fills it |
| GPU cost | Batching, routing to existing KV cache |
| Long waits | Streaming |
| Overload | Limits and load shedding |

One primary can go far when the workload is mostly reads. These are the video's reported figures, not something I can confirm.

### Going deeper

**Under-the-Hood Mechanics**

- Request coalescing turns a thousand misses into one query. A single writer stays viable while writes are small relative to reads.

**AI / Applied AI Production Mapping**

- Cache-aware, load-aware scheduling is the key idea: round robin destroys prefix reuse. Kubernetes Gateway API Inference Extension and llm-d address this.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  G["① global router"]
  APP["② app servers: auth, quota"]
  CA["③ cache with miss lock"]
  DB["④ replicas and one primary"]
  SC["⑤ inference scheduler"]
  GPU["⑥ GPU cluster batch"]
  S["⑦ stream tokens"]
  H["sticky routing creates hot cluster"]
  G --> APP --> CA --> DB
  APP --> SC --> GPU --> S
  SC -.-> H
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class G,SC ctrl
  class APP,CA,DB,GPU,S data
  class H err
```

**Production Config / Debugging**
```go
// request coalescing per process
v, err, _ := group.Do(key, func() (any, error) { return loadFromDB(ctx, key) })  // golang.org/x/sync/singleflight
```

**Staff-Level Trade-Offs and Pitfalls**

- Affinity versus balance: cap load before honouring cache locality. Replica lag breaks read-your-writes.

## NGINX vs HAProxy

- **Source:** [NGINX vs HAProxy: Which Load Balancer Should You Use?](https://www.youtube.com/shorts/0tcV5uKaGo4)
- **Source Claims:** NGINX is a web server and load balancer that can serve static content itself. HAProxy is only a load balancer, with active health checks (every 2 s by default) and a stats page in the free version; open-source NGINX detects failures passively.

### Start here

Both sit in front of several servers and share requests among them.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  C["① clients"] --> L["② proxy"]
  L --> A["③ healthy server"]
  L --> B["③ healthy server"]
  L -.->|"④ skipped"| X["failed server"]
```

| | NGINX (open source) | HAProxy |
|---|---|---|
| Serves static files | Yes | Not its job |
| Health checks | Passive: notices failed requests | Active: probes regularly |
| Stats page | Basic | Detailed |

With passive checks, a real user's request discovers the failure. With active checks, a probe usually finds it first. Pick by need: web server plus simple balancing suits NGINX; balancing as the main job suits HAProxy.

### Going deeper

**Under-the-Hood Mechanics**

- Passive checks learn from failed user requests; active checks find failures first. A check must test what matters, not just an open port.

**AI / Applied AI Production Mapping**

- For model servers, prefer least-connections or queue-aware balancing over round robin, raise read timeouts for long streams and disable buffering.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  C1["① client"]
  LB["② load balancer"]
  H1["③ replica 1"]
  H2["④ replica 2 loading weights"]
  C1 --> LB --> H1
  LB -.->|"health check fails, removed"| H2
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class LB ctrl
  class C1,H1 data
  class H2 err
```

**Production Config / Debugging**
```text
backend llm
  balance leastconn
  option httpchk GET /health
  timeout server 10m
  server a 10.0.0.1:8000 check inter 2s fall 3 rise 2
```

**Staff-Level Trade-Offs and Pitfalls**

- Aggressive checks plus a shared dependency can eject every backend at once.

## Quiz

1. One customer's agents run all night within per-minute limits and starve others at peak. What do you add?
2. Round-robin across 6 replicas gives a 15% prefix cache hit rate. What do you change, and what can go wrong?
3. All backends are marked down during a brief database blip. Why?

??? success "Answer key (try the quiz first)"

    1. Longer-window token budgets plus per-tenant fair scheduling and priority. Lowering the per-minute limit hurts normal users first.
    2. Prefix-aware or session-affinity routing with a load cap. Without the cap a popular prefix makes a hot replica.
    3. The health check depends on the database, so a shared blip fails them all. Keep liveness and routing checks local, and fail open when all are unhealthy.

## Hands-on lab

**Goal:** Build a token bucket, layer limits by requests and by LLM tokens, and compare balancing algorithms.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28 where used; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/traffic-quotas-and-scale.py`. Read it before running and predict the output.

```python
--8<-- "traffic-quotas-and-scale.py"
```

### 2. Run the experiments

#### Experiment 1

**Small prompts.** The request limit is the one that bites.

```bash
python3 labs/traffic-quotas-and-scale.py limit 100
```

```text
100 tokens per request: {'ok': 69, 'rejected: requests': 31, 'rejected: tokens': 0}
```

#### Experiment 2

**Large prompts.** Same request rate, now the token limit bites.

```bash
python3 labs/traffic-quotas-and-scale.py limit 2000
```

```text
2000 tokens per request: {'ok': 6, 'rejected: requests': 31, 'rejected: tokens': 63}
```

#### Experiment 3

**Round robin with uneven request lengths.**

```bash
python3 labs/traffic-quotas-and-scale.py balance round_robin
```

```text
round_robin: worst queue on one server = 14
```

#### Experiment 4

**Least connections.**

```bash
python3 labs/traffic-quotas-and-scale.py balance least_conn
```

```text
least_conn: worst queue on one server = 8
```

### 3. Change it yourself

- Give each user their own bucket plus one global bucket, and let one user flood.
- Return the wait time for a `Retry-After` header.
- Add "power of two random choices" and compare with least connections.

### 4. Explain it back

1. Why is a request limit not enough for an LLM API?
2. What do you charge to the bucket before you know the output length?
3. Where must limiter state live with ten gateway replicas?

### Try it on real tools (optional)

Needs Docker. nginx rate limiting:

```bash
mkdir -p /tmp/rl && cd /tmp/rl
cat > default.conf <<'EOF'
limit_req_zone $binary_remote_addr zone=z:1m rate=5r/s;
server { listen 8080; root /usr/share/nginx/html;
  location / { limit_req zone=z burst=5 nodelay; limit_req_status 429; } }
EOF
docker run -d --name lab-rl -p 127.0.0.1:18081:8080 -v "$PWD/default.conf:/etc/nginx/conf.d/default.conf:ro" nginxinc/nginx-unprivileged:stable-alpine-slim
sleep 2
for i in $(seq 1 15); do curl -s -o /dev/null -w "%{http_code} " localhost:18081; done; echo
docker rm -fv lab-rl
```

Then replace the `root` line's effect with `return 200;` inside `location` and explain why nothing gets limited (hint: nginx request phases).
