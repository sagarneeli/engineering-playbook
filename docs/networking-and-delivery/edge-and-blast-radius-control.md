# Edge and Blast-Radius Control

## Before you start

Basics: [networking](../foundations/networking.md).

| Term | Plain meaning |
|---|---|
| DDoS | A flood of traffic from many machines |
| Point of presence (PoP) | One of a provider's locations around the world |
| Anycast | The same IP address announced from many places |
| BGP | How networks tell each other what they can reach |
| NIC | Network interface card |
| XDP | Kernel code that handles a packet the moment it arrives |
| conntrack and skb | Kernel bookkeeping for connections and packets, which costs memory |
| L4 and L7 | Filtering by address and port, or by request content |
| Challenge | A test that a real browser can pass |


## Anycast plus early kernel drop

- **Source:** [How Cloudflare Stops a 31 Tbps DDoS Attack](https://www.youtube.com/shorts/9fArZYfJ0kA)
- **Source Claims:** The same IP is announced from many cities, so networks routing by shortest path split attack traffic across locations, with each site absorbing a slice. Each location filters its own share, dropping bad traffic early in the Linux kernel before other software sees it. Suspicious web visitors can be slowed or challenged.

### Start here

A flood attack sends more traffic than one site can take. **Anycast** announces the same IP address from many places, and internet routing sends each sender to a nearby one. The attack is split by geography without you doing anything per request.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  A["attackers in many countries"] --> L["site London"]
  A --> M["site Mumbai"]
  A --> N["site Newark"]
  L --> F["① drop bad packets in the kernel"] --> C["② challenge suspicious clients"] --> S["③ clean traffic to your service"]
```

| Stage | Cost per bad request |
|---|---|
| Dropped at the network card | Tiny |
| Rejected after TCP and TLS setup | Much higher |
| Rejected by the application | Highest |

So reject as early as you can tell it is bad. Early layers see only addresses and packet shape, so subtler attacks that look like real users need the later layers. Also hide the origin address, or attackers go around the edge.

### Going deeper

**Under-the-Hood Mechanics**

- Anycast: many PoPs announce the same prefix via BGP. Routers pick the best path (shortest AS-path, local-pref, etc.), so each source network lands at a "nearest" PoP. This is topology-based, not latency-measured.
- Attack dilution: a volumetric flood from a global botnet arrives proportionally at many PoPs, so no single link or machine absorbs it all (the Short's 1M req/s to 50k/80k split).
- Early drop: filtering at the XDP/eBPF hook (driver level, before skb allocation and the netfilter/conntrack path) costs far fewer cycles per packet than userspace or iptables. That is what makes line-rate mitigation feasible.
- Stateful caveat: anycast plus long-lived TCP means a BGP route change mid-connection can move packets to a different PoP, which then has no connection state. Operators manage this with route stability, ECMP consistent hashing, and short-lived or stateless protocols.
- L7 layer: rate limiting, JS or managed challenges, and reputation scoring run after the L3/L4 filtering.

**AI / Applied AI Production Mapping**

- Public LLM endpoints are expensive to abuse: a "cheap" request (long prompt, max_tokens huge) burns GPU seconds. This is an *economic* DoS (denial of wallet) that L3/L4 scrubbing does not see. Rate limit by tokens, concurrency and cost, not requests/second.
- Place the inference gateway behind an anycast/CDN edge, keep GPU origins on private addressing, and make origin IPs unroutable except from the edge.
- Streaming responses keep connections open for tens of seconds, so slowloris-style attacks and connection-table exhaustion hit AI gateways harder than typical REST APIs. Tune idle and header timeouts, and cap concurrent streams per key.
- GPU capacity is not elastic in seconds. Shed load at the edge (429 with Retry-After, priority queues) before queues build behind vLLM and blow p99.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  BOT["Botnet: millions of sources"]
  BGP["① BGP: same prefix announced from many PoPs"]
  subgraph POP1["PoP Frankfurt"]
    X1["② XDP/eBPF drop at NIC driver"]
    L7A["③ L7: rate limit by key and tokens"]
  end
  subgraph POP2["PoP Singapore"]
    X2["② XDP/eBPF drop at NIC driver"]
    L7B["③ L7: rate limit by key and tokens"]
  end
  GW["④ Inference gateway: concurrency caps"]
  Q["⑤ Request queue"]
  GPU["⑥ vLLM / Triton GPU pool"]
  DROP["Dropped early: no skb, no conntrack"]
  SHED["429 plus Retry-After: shed before queue grows"]
  BOT -->|"attack spreads by shortest path"| BGP
  BGP --> X1
  BGP --> X2
  X1 -.->|"signature match"| DROP
  X1 -->|"clean"| L7A
  X2 -->|"clean"| L7B
  L7A --> GW
  L7B --> GW
  GW -->|"admit"| Q
  GW -.->|"over budget"| SHED
  Q -->|"bounded wait"| GPU
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class BGP ctrl
  class X1,X2,L7A,L7B,GW,Q,GPU data
  class DROP,SHED err
```

**Production Config / Debugging**
```bash
# Which PoP am I hitting for an anycast address?
curl -s https://cloudflare.com/cdn-cgi/trace | grep -E 'colo|ip'
# Is XDP attached, and what is it dropping? (on your own edge nodes)
ip -details link show dev eth0 | grep -i xdp ; sudo bpftool prog show ; sudo bpftool map dump name drop_stats
# Conntrack exhaustion check on streaming gateways
conntrack -C ; sysctl net.netfilter.nf_conntrack_max
```
```yaml
# Envoy: bound streaming exposure (idle + per-key concurrency via local rate limit / circuit breaker)
circuit_breakers:
  thresholds: [{ max_connections: 5000, max_pending_requests: 200, max_requests: 3000 }]
common_http_protocol_options: { idle_timeout: 60s }
```

**Staff-Level Trade-Offs and Pitfalls**

- Anycast gives scale and DDoS absorption but weakens traffic engineering: you cannot easily pin users to a PoP, and BGP flaps can break stateful flows.
- Early-drop rules are only as good as signatures. False positives drop real users at line rate, so ship rules with canary and shadow ("count only") modes first.
- Request-rate limits protect the network, not the GPU. For AI APIs you need token-bucket budgets by estimated tokens and cost.
- Origin lock-down (allow only edge ranges, mTLS or signed headers) is the step teams skip. Leaked origin IPs bypass everything.

## Quiz

1. Your CDN-fronted chat API survives a 2 Tbps flood, then GPU queue depth explodes and p99 TTFT hits 40 s at modest request rates. What is happening and what do you change first?
2. After moving the gateway to anycast, 0.5% of long streamed generations reset mid-response with no deploys. Hypothesis and mitigation?
3. Design the limit policy for a public inference API: what dimensions do you meter and where is each enforced?

??? success "Answer key (try the quiz first)"

    1. Economic DoS: edge absorbed bytes but the attacker (or a bug) sends *valid, expensive* requests (huge prompts, high max_tokens). Queue depth rises and TTFT balloons. First move: admission control by estimated tokens and concurrency per key at the gateway, with 429 and Retry-After, then bounded queue wait and priority tiers. More network scrubbing won't help; autoscaling GPUs is too slow (minutes).
    2. A BGP path change moves in-flight TCP flows to a different PoP with no state, causing resets. Mitigate with QUIC (Connection IDs plus CID-aware routing), resumable streams (a request ID the client can reattach to, using last-event-id semantics), route-stability practices and consistent hashing. Runner-up "raise timeouts" doesn't address state loss.
    3. Meter: requests/s (edge, cheap), concurrent streams per key (gateway), input and output tokens/min and estimated cost per key (gateway, pre-admission using prompt length plus capped max_tokens), plus global GPU-queue-based load shedding (protects the fleet). Per-key budgets protect fairness, global shedding protects p99.

## Hands-on lab

**Goal:** Simulate anycast spreading an attack and the value of dropping early.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). 

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/edge-and-blast-radius-control.py`. Read it before running and predict the output.

```python
--8<-- "edge-and-blast-radius-control.py"
```

### 2. Run the experiments

#### Experiment 1

**One site, filtering in the application.** Attack swamps it.

```bash
python3 labs/edge-and-blast-radius-control.py 1 app
```

```text
pops=1 drop_at=app: busiest site at 500% of capacity, good traffic served 20%
```

#### Experiment 2

**Anycast to eight sites.** The load spreads.

```bash
python3 labs/edge-and-blast-radius-control.py 8 app
```

```text
pops=8 drop_at=app: busiest site at 63% of capacity, good traffic served 100%
```

#### Experiment 3

**One site, dropping at the NIC (XDP-style).** Rejecting is 50 times cheaper.

```bash
python3 labs/edge-and-blast-radius-control.py 1 nic
```

```text
pops=1 drop_at=nic: busiest site at 34% of capacity, good traffic served 100%
```

#### Experiment 4

**Both together.**

```bash
python3 labs/edge-and-blast-radius-control.py 8 nic
```

```text
pops=8 drop_at=nic: busiest site at 4% of capacity, good traffic served 100%
```

### 3. Change it yourself

- Make one site attract 60% of traffic (anycast follows routing, not load).
- Remove that site and see where its traffic goes.
- Add false positives: drop 2% of good traffic at the NIC.

### 4. Explain it back

1. Why can anycast not rebalance by load on its own?
2. What can an XDP filter not inspect cheaply?
3. What is the blast radius of a bad filter rule pushed to every site?
