# Protocols and Fan-out

## Before you start

Basics: [networking](../foundations/networking.md) and [databases](../foundations/databases.md).

| Term | Plain meaning |
|---|---|
| Protocol | Agreed rules for talking |
| Recursive resolver | The server that looks a name up on your behalf |
| Authoritative server | The server that holds the real answer for a domain |
| Root and TLD servers | The top of the naming tree, and the ones for endings like .com |
| HTTP method | The verb of a request: GET, POST, QUERY |
| Safe | Changes nothing |
| Fan-out | One message delivered to many recipients |
| Persist | Save durably |
| Channel server and gateway server | Coordinates one channel, and holds users' open connections |
| Vitess | A layer that routes queries to the right MySQL shard |


## DNS resolution and caching

- **Source:** [How DNS Finds a Website's IP Address](https://www.youtube.com/shorts/wEjgtknhLUQ)
- **Source Claims:** Browser cache, then OS cache, then a recursive resolver (usually UDP 53), which walks root, TLD and authoritative servers and returns the answer; caching at every layer keeps it fast.

### Start here

Computers connect to addresses, people type names. **DNS** translates, and it caches at every step so it rarely has to do the full lookup.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant B as Browser and OS cache
  participant R as Resolver
  participant Rt as Root
  participant T as .com servers
  participant A as example.com servers
  B->>R: ① www.example.com?
  R->>Rt: ② who handles .com?
  R->>T: ③ who handles example.com?
  R->>A: ④ address of www?
  A-->>R: ⑤ address plus TTL
  R-->>B: ⑥ answer, cached
```

The **TTL** says how long the answer may be reused. Long TTL means fewer lookups and slower changes. Before moving a service, lower the TTL a day or more ahead, then raise it afterwards.

### Going deeper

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

### Start here

Search requests often need a large, structured filter. Neither common method fits.

| Method | Body | Safe to retry | Cacheable |
|---|---|---|---|
| GET | Not reliable | Yes | By URL |
| POST | Yes | Not assumed | Rarely |
| QUERY | Yes | Yes | By URL and body |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  C["① client sends QUERY with filter in body"] --> P["② proxy knows it changes nothing"]
  P -->|"③ may retry on failure"| S["④ server"]
```

**Safe** means it asks without changing anything. **Idempotent** means doing it twice has the same effect as once. Those promises let software retry and cache. Check that your gateway, firewall and framework accept the method before relying on it.

### Going deeper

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

### Start here

One message in a channel with thousands of members must reach everyone quickly and never be lost.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  U["① send"] --> W["② check permission"] --> DB["③ save to database"]
  DB --> CH["④ channel server"]
  CH --> G1["⑤ gateway Europe"] --> A["members there"]
  CH --> G2["⑤ gateway US"] --> B["members there"]
```

**Save before delivering.** If delivery fails, the message still exists and clients fetch what they missed.

**Why two hops.** The channel server sends one copy per gateway, not one per person. Each gateway holds the long-lived connections and copies locally.

| Choice | Effect |
|---|---|
| Shard by channel ID | A channel's history sits together |
| Very large channel | One hot shard |

### Going deeper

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

## Hands-on lab

**Goal:** Watch DNS caching serve a stale record, send an HTTP QUERY request, and build persist-then-fan-out.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28 where used; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/protocols-and-fan-out.py`. Read it before running and predict the output.

```python
--8<-- "protocols-and-fan-out.py"
```

### 2. Run the experiments

#### Experiment 1

**Long TTL.** A failover at t=50 is not seen until the cache expires.

```bash
python3 labs/protocols-and-fan-out.py dns 300
```

```text
ttl=300s: clients sent 250 of 400 requests to the dead address
```

#### Experiment 2

**Short TTL.** Faster failover, ten times the lookups.

```bash
python3 labs/protocols-and-fan-out.py dns 30
```

```text
ttl=30s: clients sent 10 of 400 requests to the dead address
```

#### Experiment 3

**HTTP QUERY.** A safe request with a body. Whether proxies pass it through is a separate question.

```bash
python3 labs/protocols-and-fan-out.py query
```

```text
200 results for {"q":"kafka","limit":5}
```

#### Experiment 4

**Persist, then push.** A disconnected client catches up from its cursor.

```bash
python3 labs/protocols-and-fan-out.py fanout
```

```text
carol missed, fetched by cursor: ['deploy done']
bob received: ['hi', 'deploy done']
```

### 3. Change it yourself

- Count DNS lookups for each TTL.
- Deliver a message twice and make the client deduplicate by sequence number.
- Fan out to 10,000 members and time it. Where would you shard?

### 4. Explain it back

1. Why do clients sometimes ignore your TTL?
2. What does QUERY give you that POST does not?
3. What breaks if you push before persisting?

### Try it on real tools (optional)

```bash
dig +noall +answer example.com; sleep 5; dig +noall +answer example.com   # watch the TTL count down
dig +trace example.com
```
