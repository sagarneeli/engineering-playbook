# Protocols and Fan-out

## DNS resolution and caching

- **Source:** [How DNS Finds a Website's IP Address](https://www.youtube.com/shorts/wEjgtknhLUQ)
- **Source Claims:** Browser cache, then OS cache, then a recursive resolver (usually UDP 53), which walks root, TLD and authoritative servers and returns the answer; caching at every layer keeps it fast.

**Under-the-Hood Mechanics**

- TTL sets how long stale answers survive; negative answers are cached too. Long-lived connections and some runtimes ignore DNS changes entirely.
- In Kubernetes, ndots:5 makes external names try several search suffixes first.

**AI / Applied AI Production Mapping**

- Agents calling external APIs at high rate load CoreDNS; DNS failover does nothing for pooled gRPC or HTTP/2 connections unless they are aged out.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  A["① app and OS cache"]
  R["② recursive resolver"]
  RT["③ root"]
  T["④ TLD"]
  AU["⑤ authoritative"]
  S["stale cache after failover"]
  A --> R
  R --> RT
  R --> T
  R --> AU
  R -.-> S
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class RT,T,AU ctrl
  class A,R data
  class S err
```

**Production Config / Debugging**
```bash
dig +trace example.com
dig example.com | grep -A2 'ANSWER SECTION'     # remaining TTL
kubectl exec <pod> -- cat /etc/resolv.conf      # search list and ndots
```

**Staff-Level Trade-Offs and Pitfalls**

- Low TTL speeds failover but raises query load. A trailing dot or lower ndots cuts lookups.

## HTTP QUERY

- **Source:** [What Is the New HTTP QUERY Method?](https://www.youtube.com/shorts/kTBWEkqBIgg)
- **Source Claims:** GET puts filters in a length-limited URL and its body is unreliable; POST carries a body but is not assumed safe or retriable or cacheable for reuse. QUERY carries a body and is defined as safe and idempotent, so it can be retried and cached by body. Intermediary support may lag.

**Under-the-Hood Mechanics**

- A cache key must include the body and content type; normalisation affects hit rate.

**AI / Applied AI Production Mapping**

- Vector and hybrid search requests (large filters, embeddings) fit QUERY. LLM completions are costly and nondeterministic, so cache them only deliberately.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  C1["① QUERY with body"]
  E["② CDN keys on URL and body"]
  O["③ origin"]
  F["proxy rejects unknown method"]
  C1 --> E
  E -->|"miss"| O
  C1 -.-> F
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class E ctrl
  class C1,O data
  class F err
```

**Production Config / Debugging**
```bash
curl -i -X QUERY https://api.example.com/search -H 'content-type: application/json' -d '{"brand":["nike"]}'
# test through every proxy, WAF and CDN in the path; keep a POST fallback
```

**Staff-Level Trade-Offs and Pitfalls**

- Authenticated results must be keyed per user or not shared-cached.

## Slack fan-out: persist, then deliver through channel and gateway servers

- **Source:** [How Slack Works](https://www.youtube.com/shorts/YVt6vTpYpwY)
- **Source Claims:** The web server authorizes and stores the message in sharded MySQL (by channel ID, routed by Vitess), then hands it to a channel server; regional gateway servers holding WebSockets subscribe and fan out. Offline users catch up from the database.

**Under-the-Hood Mechanics**

- Fan-out is two-level: once per gateway, then per connection. Very large channels make hot shards and hot channel servers.

**AI / Applied AI Production Mapping**

- Multi-user AI sessions: stream tokens through the same pub/sub path, persist the final message, and coalesce token deltas before fan-out.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  P["① sender"]
  W["② web server: authz"]
  DB["③ shard by channel"]
  CH["④ channel server"]
  G["⑤ regional gateways"]
  U["⑥ members"]
  H["hot channel"]
  P --> W --> DB
  W --> CH --> G --> U
  CH -.-> H
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class W,CH ctrl
  class P,DB,G,U data
  class H err
```

**Production Config / Debugging**
```bash
# alert on per-channel-server fan-out lag, gateway send-queue depth and reconnect rate
ss -tn state established | wc -l
```

**Staff-Level Trade-Offs and Pitfalls**

- Persist before delivering, so a lost push is recoverable; clients need a cursor to catch up and dedupe.

## Quiz

1. After a regional failover, half your inference clients still hit the dead region. Why?
2. Should you cache QUERY results for a permissioned search API? Under what key?
3. A 50k-member channel with a streaming AI bot overloads gateways. What do you change?

??? success "Answer key (try the quiz first)"

    1. Cached DNS answers and long-lived connections never re-resolve. Set connection max age, and use anycast or health-checked load balancing.
    2. Only with user or permission set in the key, a short TTL and invalidation on permission change; otherwise do not shared-cache.
    3. Coalesce deltas on a short interval, shard the channel's fan-out, and send the final persisted message. Bigger gateways only postpone it.
