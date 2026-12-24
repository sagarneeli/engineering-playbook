# Real-Time Delivery and Routing

## Before you start

Basics: [networking](../foundations/networking.md).

| Term | Plain meaning |
|---|---|
| Polling and push | Asking repeatedly, or being told |
| Kafka | A durable log many services can read |
| Map matching | Correcting noisy GPS onto the road |
| Interpolation | Filling the gap between two known points |
| Media server or SFU | Selective forwarding unit: copies video packets to participants |
| Default gateway | The router you send anything non-local to |
| MAC address | The hardware address used on the local link |
| Frame | The wrapper carrying a packet across one link |
| Prefix such as /24 | A block of addresses; a bigger number is more specific |
| NAT and BGP | Address swapping at your router; route sharing between networks |


## Uber driver location: ingest log, map matching, push over a held connection

- **Source:** [How Uber Tracks Your Driver in Real Time](https://www.youtube.com/shorts/Jl74fI6gjhI)
- **Source Claims:** The driver app uploads GPS every 4 s; updates go through Kafka so many services read independently; map matching corrects noisy GPS; polling (at one point 80% of gateway requests) was replaced by push: an event service decides who to notify, the API gateway builds the message, and a connection service sends it over an open gRPC stream; the phone interpolates between points.

### Start here

Riders want to see the car move. Having each phone ask "anything new?" wastes requests, so the server **pushes** when something changes.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  D["① driver sends position every 4 s"] --> K["② Kafka"]
  K --> M["③ snap to road"] --> E["④ who needs to know?"] --> G["⑤ build message"] --> S["⑥ send down open stream"] --> R["⑦ rider app animates between points"]
  K --> O["other consumers: pricing, analytics"]
```

| Polling | Push |
|---|---|
| Many empty replies | Sends only on change |
| Simple | Must hold many open connections |

**Arithmetic** (illustrative): 1 million drivers reporting every 4 seconds is 250,000 updates a second. Interpolation on the phone is why movement looks smooth despite 4 second gaps. When connections drop at once, clients should reconnect with random delays.

### Going deeper

**Under-the-Hood Mechanics**

- Push needs a connection registry: user ID to the server holding the socket. That makes connection servers stateful.
- Deploys and failures drop many connections at once; reconnect needs jittered backoff and resume.

**AI / Applied AI Production Mapping**

- Token streaming and agent progress events are the same shape. Keep the generation in a log keyed by request ID so a reconnecting client resumes rather than re-running inference.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  D["① driver GPS every 4s"]
  K["② Kafka"]
  M["③ map matching"]
  F["④ event service: who needs this"]
  G["⑤ gateway: build payload"]
  C1["⑥ connection server holding the stream"]
  R["⑦ rider app interpolates"]
  X["server restart: reconnect storm"]
  D --> K --> M --> F --> G --> C1 --> R
  C1 -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class F,G ctrl
  class D,K,M,C1,R data
  class X err
```

**Production Config / Debugging**
```bash
ss -tan state established '( sport = :443 )' | wc -l    # open streams per connection server
# gRPC: set keepalive and max connection age with jitter so rebalancing is gradual
```

**Staff-Level Trade-Offs and Pitfalls**

- Push cuts waste but adds state; polling is fine at small scale.
- Interpolation hides staleness, so expose an age indicator.

## Zoom: forwarding media routers and nearest-edge ingest

- **Source:** [How Zoom Connects People Across the World](https://www.youtube.com/shorts/s_oDfJJqRbw)
- **Source Claims:** Clients send video to a server that forwards packets without decoding (multimedia router). Each client picks a nearby data center after testing; data centers are linked by Zoom's own network; zone controllers pick a lightly loaded router and report to a global controller; about 50% spare capacity absorbs a data center loss with a brief freeze.

### Start here

In a call with 10 people, sending your video to each of the other 9 would overwhelm a home upload. Instead you send **one** stream to a server that copies it.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  subgraph Mesh["Mesh: 9 uploads each"]
    direction LR
    A["you"] --> B["each other person"]
  end
  subgraph SFU["Forwarding router: 1 upload"]
    direction LR
    Y["you"] -->|"one stream"| R["media router"] -->|"copies"| O["others"]
  end
```

| Server type | Work | Delay |
|---|---|---|
| Forwarding | Copies packets | Low |
| Mixing | Decodes, combines, encodes | Higher, costly |

Clients can send several qualities so the router picks one per viewer. Choosing a nearby data center shortens the public internet part of the path.

### Going deeper

**Under-the-Hood Mechanics**

- A forwarding unit (SFU) scales far better than decoding and mixing, because its cost is bandwidth rather than transcoding CPU.
- Placement is two-level: client-measured latency picks the region, controller load picks the server.

**AI / Applied AI Production Mapping**

- Voice agents and realtime multimodal APIs use the same shape: terminate near the user, carry over a private backbone to GPU regions.
- GPU capacity rarely has 50% spare; plan degraded models as the N+1.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  A["① client probes nearby sites"]
  Z["② zone controller picks router"]
  R1["③ media router Tokyo: forward only"]
  R2["④ media router New York"]
  J["⑤ other participant"]
  F["site down: reconnect elsewhere"]
  A --> Z --> R1
  R1 -->|"private backbone"| R2 --> J
  R1 -.-> F
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class Z ctrl
  class A,R1,R2,J data
  class F err
```

**Production Config / Debugging**
```bash
mtr -rwbzc 100 <edge-host>     # loss and jitter per hop
# WebRTC clients: inspect chrome://webrtc-internals for RTT, jitter, packet loss
```

**Staff-Level Trade-Offs and Pitfalls**

- Client-chosen placement needs server-side load override.
- Headroom is a direct cost line; decide which features degrade first.

## Hop-by-hop forwarding: longest prefix, frames and BGP

- **Source:** [How Do Routers Know Where to Send Your Packet?](https://www.youtube.com/shorts/RsJWze1YP8U)
- **Source Claims:** The host sends off-subnet traffic to its default gateway inside a frame addressed to the gateway MAC; NAT swaps the source; each router picks the most specific matching route and rewraps the packet in a new frame while the destination IP stays; networks advertise prefixes to each other with BGP.

### Start here

No router knows the full route. Each one answers only: **which neighbour gets this next?**

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  H["① your laptop"] -->|"② frame to gateway MAC"| G["③ home router: NAT"] --> A["④ provider router"] --> B["⑤ another network"] --> S["⑥ server"]
```

| Address | Changes at each hop? | Purpose |
|---|---|---|
| MAC | Yes | Reach the next device |
| Destination IP | No | Final target |
| Source IP | At NAT | Replies return |

If two routes match, the **longer prefix** wins: `10.1.0.0/16` beats `10.0.0.0/8` for 10.1.2.3. Networks tell each other which prefixes they can reach using BGP, so a wrong announcement can pull traffic away from its real owner.

### Going deeper

**Under-the-Hood Mechanics**

- Longest-prefix match selects /24 over /8 regardless of source preference; that is why more-specific hijacks work.
- Path MTU matters: overlays add headers, and blocked ICMP causes large packets to vanish.

**AI / Applied AI Production Mapping**

- Cross-node GPU traffic over overlay networks can hit MTU and encapsulation overhead; use jumbo frames or host networking for collective traffic where appropriate.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  H["① host"]
  GW["② gateway: NAT"]
  A["③ router A: longest prefix"]
  B["④ router B"]
  S["⑤ destination"]
  M["MTU too small and ICMP blocked: stalls"]
  H -->|"new MAC frame"| GW --> A --> B --> S
  B -.-> M
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class GW ctrl
  class H,A,B,S data
  class M err
```

**Production Config / Debugging**
```bash
ip route get 142.250.183.238
ping -M do -s 8972 <peer>     # Linux: verify jumbo frames end to end (9000 MTU)
traceroute -n <host>
```

**Staff-Level Trade-Offs and Pitfalls**

- Symptoms of MTU trouble: small requests work, large ones hang.

## Quiz

1. A deploy of your streaming gateway causes a spike of duplicate LLM generations. Why, and how do you prevent it?
2. Voice agent latency is fine in-region but poor for users abroad with good last-mile links. What do you change first?
3. Multi-node training on a new overlay network hangs only on large transfers. Diagnose.

??? success "Answer key (try the quiz first)"

    1. Dropped streams were retried as new requests. Use request IDs, resumable output buffers, graceful drain and jittered reconnect. Longer timeouts do not help a restarting server.
    2. Terminate media near users and carry it over a private backbone, or place inference in more regions. A bigger GPU does not remove transit distance.
    3. MTU mismatch from encapsulation with ICMP blocked. Verify with do-not-fragment pings, then align MTU. Raising timeouts only delays the hang.

## Hands-on lab

**Goal:** Implement longest-prefix routing, measure a selective forwarding unit against a mesh, and snap noisy GPS to a road.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28 where used; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/real-time-delivery-and-routing.py`. Read it before running and predict the output.

```python
--8<-- "real-time-delivery-and-routing.py"
```

### 2. Run the experiments

#### Experiment 1

**Longest prefix wins.**

```bash
python3 labs/real-time-delivery-and-routing.py route 10.1.2.9 10.1.9.9 10.9.9.9 8.8.8.8
```

```text
10.1.2.9     matches ['0.0.0.0/0', '10.0.0.0/8', '10.1.0.0/16', '10.1.2.0/24'] -> rack-2
10.1.9.9     matches ['0.0.0.0/0', '10.0.0.0/8', '10.1.0.0/16'] -> cluster
10.9.9.9     matches ['0.0.0.0/0', '10.0.0.0/8'] -> corp
8.8.8.8      matches ['0.0.0.0/0'] -> internet
```

#### Experiment 2

**Small call.**

```bash
python3 labs/real-time-delivery-and-routing.py sfu 4
```

```text
4 people: mesh uplink 4.5 Mbps each, SFU uplink 1.5 Mbps each, SFU egress 18 Mbps
```

#### Experiment 3

**Large call.** Mesh uplink is impossible for home connections; the cost moves to the server egress.

```bash
python3 labs/real-time-delivery-and-routing.py sfu 50
```

```text
50 people: mesh uplink 73.5 Mbps each, SFU uplink 1.5 Mbps each, SFU egress 3675 Mbps
```

#### Experiment 4

**Map matching, simplified.** Noisy points snapped to a straight road.

```bash
python3 labs/real-time-delivery-and-routing.py gps
```

```text
raw (  0,  -9.4)  matched (0, 0.0)
raw ( 20,  -9.2)  matched (20, 0.0)
raw ( 40,   5.4)  matched (40, 0.0)
raw ( 60, -18.4)  matched (60, 0.0)
raw ( 80,  -1.1)  matched (80, 0.0)
```

### 3. Change it yourself

- Add a `/32` route and a second equal-length route. How would a real router choose?
- Make the SFU forward only the 4 loudest speakers and recompute egress.
- Add a second parallel road and decide which one a point belongs to using the previous point.

### 4. Explain it back

1. What changes hop by hop: the IP address or the MAC address?
2. Why does an SFU not decode video?
3. What happens when 100,000 drivers reconnect at once?

### Try it on real tools (optional)

```bash
route -n get 8.8.8.8      # which route and interface macOS picks
netstat -rn | head -20
traceroute -m 15 8.8.8.8
```
