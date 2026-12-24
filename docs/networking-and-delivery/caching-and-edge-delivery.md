# Caching and Edge Delivery

## Before you start

Basics: [networking](../foundations/networking.md).

| Term | Plain meaning |
|---|---|
| Cache hit and miss | The copy was there, or it was not |
| CDN | Servers worldwide keeping copies of your files |
| Origin and edge | Your real server, and a copy location near users |
| Cache-Control | A response header saying how long a copy may be kept |
| Invalidate or purge | Removing a copy before it expires |
| Stampede | Many misses at once all hitting the origin |
| Coalescing | Letting one request fetch while the others wait |
| Semantic cache | Reusing an answer for a question that *means* the same |


## Pull vs. push CDN

- **Source:** [Pull CDN vs Push CDN](https://www.youtube.com/shorts/TNKhwvR-hxg)
- **Source Claims:** Pull: the edge fetches from the origin on the first miss and keeps it per Cache-Control; the first user pays the latency and users can see stale content until expiry. Push: you upload ahead of demand (Netflix Open Connect, filled overnight) and pay to store everything. Use pull when demand is unpredictable, push for large predictable content; they can be mixed.

### Start here

Distance costs time, so a **CDN** keeps copies close to users. The question is how the copy gets there.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant U as User
  participant E as Edge
  participant O as Origin
  U->>E: ① first request
  E->>O: ② miss, fetch
  O-->>E: ③ file plus Cache-Control
  E-->>U: ④ reply, slower this once
  U->>E: ⑤ next request
  E-->>U: ⑥ served from edge
```

That is **pull**. With **push**, you send files to the edges before anyone asks.

| | Pull | Push |
|---|---|---|
| First user | Pays the delay | Already fast |
| Storage | Only what is requested | Everything uploaded |
| Best for | Unpredictable traffic | Known releases |

Put a version or hash in filenames so a new release is a new URL and you never wait for old copies to expire.

### Going deeper

**Under-the-Hood Mechanics**

- Freshness is governed by TTL, revalidation (ETag, If-Modified-Since) and explicit purge. Versioned URLs (content hash) beat purging.
- A popular object expiring can stampede the origin; request coalescing and stale-while-revalidate limit that.

**AI / Applied AI Production Mapping**

- Model weights and container images are the push case: predictable and huge. Pre-seed them to regions and nodes before a rollout; pull-on-first-miss makes cold start the slowest path.
- Token streams are personal and live, so they pass through the edge uncached. Disable proxy buffering for SSE.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  U["① user request"]
  E["② edge cache"]
  O["③ origin"]
  R["④ release pipeline"]
  S["stampede: many misses at once"]
  U --> E
  E -->|"miss: pull, then store per Cache-Control"| O
  R -.->|"push ahead of demand"| E
  E -->|"hit"| U
  E -.-> S
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class R ctrl
  class U,E,O data
  class S err
```

**Production Config / Debugging**
```bash
curl -sI https://cdn.example.com/a.png | grep -iE 'cache-control|age|etag|x-cache|cf-cache-status'
# SSE through a proxy: send "X-Accel-Buffering: no" (NGINX) and Cache-Control: no-store
```

**Staff-Level Trade-Offs and Pitfalls**

- Push buys first-request latency with storage and deployment complexity.
- Caching anything authenticated needs a correct cache key, or one user receives another's data.

## Why a cache beats a database even when both are in RAM

- **Source:** [Interview: Why Is Cache Faster Than a Database?](https://www.youtube.com/shorts/0Ofxm7p2aYc)
- **Source Claims:** RAM vs. disk is only part of it. A database parses SQL, plans, searches, counts and sorts on every request; a cache stores the computed answer under a key. The database calculates, the cache remembers.

### Start here

Both can hold data in memory, yet one does far more work per request.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  subgraph D["Database"]
    direction LR
    P["parse"] --> PL["plan"] --> S["search and join"] --> A["count and sort"] --> R1["result"]
  end
  subgraph C["Cache"]
    direction LR
    K["hash the key"] --> R2["stored result"]
  end
```

"Top 10 products this week" may join and sort thousands of rows each time. A cache stores those 10 rows once under a key.

| The hard part | Question |
|---|---|
| Freshness | When is the stored answer wrong? |
| Stampede | What if many miss at once? |
| Safety | Does the key include the user or tenant? |

A cache is a trade: you accept slightly old answers for much less work.

### Going deeper

**Under-the-Hood Mechanics**

- Database cost per query includes parsing, planning, MVCC visibility checks, locks and aggregation, even when pages sit in the buffer pool.
- Caching adds a second source of truth: invalidation, TTL and stampede control are the real work.

**AI / Applied AI Production Mapping**

- Same principle at three layers of LLM serving: exact response cache, semantic cache (embedding similarity) and prefix (KV) cache that skips recomputing shared system prompts.
- Semantic caches can return a confidently wrong answer for a similar but different question. Scope keys by tenant, model and prompt version.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  Q["① request"]
  X["② exact cache lookup"]
  S["③ semantic cache with threshold"]
  P["④ model server with prefix KV cache"]
  A["answer"]
  W["wrong hit: threshold too loose or tenant not in key"]
  Q --> X
  X -->|"miss"| S
  S -->|"miss"| P
  X -->|"hit"| A
  S -->|"hit"| A
  P --> A
  S -.-> W
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class Q ctrl
  class X,S,P,A data
  class W err
```

**Production Config / Debugging**
```bash
redis-cli info stats | grep -E 'keyspace_hits|keyspace_misses|evicted_keys'
vllm serve <model> --enable-prefix-caching    # then watch prefix cache hit metrics on /metrics
```

**Staff-Level Trade-Offs and Pitfalls**

- Hit rate without a correctness metric is a vanity number for semantic caching.
- Put stable content first in prompts; a timestamp at the top destroys prefix reuse.

## Quiz

1. A new model version rollout takes 20 minutes per replica because of weight pulls. Redesign distribution.
2. Prefix-cache hit rate fell from 70% to 2% after a harmless prompt change. What happened?
3. A semantic cache cut cost 30% and then a tenant saw another tenant's answer. Root cause and fix?

??? success "Answer key (try the quiz first)"

    1. Push weights ahead of rollout (regional object store, node-local cache, preload job) and gate the rollout on presence. A bigger network only shortens a pull that should not be on the critical path.
    2. Something variable moved into the start of the prompt, so prefixes no longer match. Move variable content to the end. Adding replicas does not restore reuse.
    3. The cache key lacked tenant scope. Partition by tenant, model and prompt version, and add an isolation test. Raising the similarity threshold does not fix isolation.

## Hands-on lab

**Goal:** See pull caching, a stampede, request coalescing, push pre-warming and a too-loose semantic cache.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28 where used; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/caching-and-edge-delivery.py`. Read it before running and predict the output.

```python
--8<-- "caching-and-edge-delivery.py"
```

### 2. Run the experiments

#### Experiment 1

**Stampede.** 100 requests miss together.

```bash
python3 labs/caching-and-edge-delivery.py naive
```

```text
naive: 100 requests, origin calls=100, wall=0.2s
```

#### Experiment 2

**Request coalescing.** One request fills the cache, the rest wait.

```bash
python3 labs/caching-and-edge-delivery.py coalesce
```

```text
coalesce: 100 requests, origin calls=1, wall=0.2s
```

#### Experiment 3

**Push (pre-warm).** Content is at the edge before demand. The one origin call is the push itself.

```bash
python3 labs/caching-and-edge-delivery.py push
```

```text
push: 100 requests, origin calls=1, wall=0.0s
```

#### Experiment 4

**Semantic cache, loose.** Word overlap stands in for embeddings. Note which wrong question gets a hit.

```bash
python3 labs/caching-and-edge-delivery.py semantic 0.7
```

```text
1.00 HIT  how do i delete my account
0.71 HIT  how can i delete my account
0.71 HIT  how do i delete my invoice
```

#### Experiment 5

**Strict.** No wrong hits, but a valid paraphrase now misses.

```bash
python3 labs/caching-and-edge-delivery.py semantic 0.9
```

```text
1.00 HIT  how do i delete my account
0.71 MISS how can i delete my account
0.71 MISS how do i delete my invoice
```

### 3. Change it yourself

- Add a TTL and make entries expire while requests arrive.
- Add stale-while-revalidate: serve the old value while one thread refreshes.
- Put a tenant ID in the cache key and show why it matters.

### 4. Explain it back

1. When is push worth its cost over pull?
2. Why is a cache faster than a database that already has the page in RAM?
3. Can any threshold make a semantic cache fully safe?

### Try it on real tools (optional)

Needs Docker. nginx in front of an origin, with coalescing (`proxy_cache_lock`) on:

```bash
mkdir -p /tmp/cdn && cd /tmp/cdn
cat > default.conf <<'EOF'
proxy_cache_path /tmp/cache keys_zone=z:1m;
server { listen 8080;
  location / { proxy_pass http://host.docker.internal:9000; proxy_cache z;
    proxy_cache_valid 200 10s; proxy_cache_lock on; add_header X-Cache $upstream_cache_status; } }
EOF
python3 -m http.server 9000 --bind 127.0.0.1 > origin.log 2>&1 &
docker run -d --name lab-edge -p 127.0.0.1:18080:8080 -v "$PWD/default.conf:/etc/nginx/conf.d/default.conf:ro" nginxinc/nginx-unprivileged:stable-alpine-slim
sleep 2
curl -sI localhost:18080/ | grep X-Cache
curl -sI localhost:18080/ | grep X-Cache
docker rm -fv lab-edge; kill $!
```
