# Caching and Edge Delivery

## Pull vs. push CDN

- **Source:** [Pull CDN vs Push CDN](https://www.youtube.com/shorts/TNKhwvR-hxg)
- **Source Claims:** Pull: the edge fetches from the origin on the first miss and keeps it per Cache-Control; the first user pays the latency and users can see stale content until expiry. Push: you upload ahead of demand (Netflix Open Connect, filled overnight) and pay to store everything. Use pull when demand is unpredictable, push for large predictable content; they can be mixed.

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
