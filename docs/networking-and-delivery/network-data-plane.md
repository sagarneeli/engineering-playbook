# Network Data Plane

## Before you start

Basics: [networking](../foundations/networking.md). Read that first; this page is about what goes wrong with TCP.

| Term | Plain meaning |
|---|---|
| Stream | One independent sequence of bytes, such as one request's response |
| Multiplexing | Many streams sharing one connection |
| Head-of-line blocking | One stuck item holding up everything behind it |
| Handshake | The opening exchange that sets up a connection |
| 0-RTT and 1-RTT | Sending data immediately, or after one round trip |
| Connection ID | A label that identifies a connection even if your IP changes |
| Congestion control | Slowing down when the network is full |


## QUIC / HTTP/3: stream-level loss isolation, 1-RTT setup, connection migration

- **Source:** [What is QUIC Protocol?](https://www.youtube.com/shorts/NgWeyDIfbOw)
- **Source Claims:** TCP treats all HTTP/2 streams as one byte stream, so a loss blocks unrelated streams (head-of-line blocking). QUIC runs over UDP with its own reliability and encryption, keeps per-stream data separate, combines transport and TLS handshakes (typically 1 RTT vs. 2 for TCP+TLS 1.3), and supports connection migration across network changes.

### Start here

HTTP/2 sends many requests over one TCP connection. TCP promises bytes **in order**, so one lost packet holds back everything behind it, including unrelated requests.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  subgraph T["TCP: one queue"]
    direction LR
    A1["image packet lost"] --> B1["script waits"] --> C1["data waits"]
  end
  subgraph Q["QUIC: independent streams"]
    direction LR
    A2["image waits for resend"]
    B2["script delivered"]
    C2["data delivered"]
  end
```

| | TCP + TLS 1.3 | QUIC |
|---|---|---|
| Round trips before request | 2 | 1, or 0 when resuming |
| Loss affects | All streams | One stream |
| Network change | New connection | Continues by connection ID |

0-RTT data can be replayed by an attacker, so use it only for requests safe to repeat. Some networks block UDP, so clients keep TCP as a fallback.

### Going deeper

**Under-the-Hood Mechanics**

- TCP HoL: the kernel delivers an in-order byte stream, so a gap withholds all later bytes from the application even if they belong to other HTTP/2 streams.
- QUIC puts stream multiplexing *in the transport*. Each stream has its own offset space. Loss recovery and flow control exist per connection and per stream. Packets carry frames from different streams, and a lost packet only stalls the streams whose frames it carried.
- Handshake: TLS 1.3 is embedded in QUIC's CRYPTO frames, so transport and crypto params are negotiated together (1-RTT, and 0-RTT resumption with replay caveats).
- Migration: connections are identified by Connection IDs, not the 4-tuple. A new client IP/port triggers path validation (PATH_CHALLENGE/RESPONSE) and the connection continues.
- Operational cost: QUIC lives in user space, so you pay CPU per packet (encryption of every packet, UDP syscalls; mitigated by GSO/GRO, `sendmmsg`, and kernel/NIC offloads). L4 load balancers must route by Connection ID, not 5-tuple, or migration and NAT rebinding break flows. Middleboxes that throttle or block UDP/443 force fallback to TCP.

**AI / Applied AI Production Mapping**

- LLM serving streams tokens as long-lived responses (SSE or chunked HTTP). Over TCP, packet loss on mobile or Wi-Fi stalls *all* in-flight streams on the connection. TTFT is mostly model-side, but time-between-tokens jitter and tail latency on lossy links are transport-side, and QUIC helps here.
- Mobile clients switching Wi-Fi to LTE mid-generation: with TCP the stream dies and the user re-prompts (re-paying prefill and the tokens). With QUIC migration the generation survives.
- Parallel tool calls and multimodal uploads (image plus audio plus JSON) benefit from independent streams.
- Backend caveat: most inference gRPC/internal traffic stays on HTTP/2 over TCP inside the datacenter, where loss is rare and kernel TCP is highly optimized. QUIC's wins are at the lossy, mobile edge, not the cluster interior.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant C as Client app
  participant Q as QUIC stack user space
  participant N as Network
  participant S as Edge / inference gateway
  C->>Q: ① open 3 streams: stream 4 page, stream 8 image, stream 12 token SSE
  Q->>N: ② Initial packet with ClientHello, 1 RTT handshake
  N->>S: UDP/443 routed by Connection ID
  S-->>Q: ③ ServerHello plus params, request can ride on 1-RTT keys
  Q->>N: ④ packet N carries frames from stream 8 image
  N--xS: ⑤ packet N lost
  Note over Q,S: only stream 8 waits for retransmit. Streams 4 and 12 keep delivering tokens
  S-->>Q: ⑥ ACK gap, sender retransmits stream 8 frames in a new packet number
  C->>Q: ⑦ phone switches Wi-Fi to LTE, new source IP
  Q->>S: ⑧ same Connection ID plus PATH_CHALLENGE
  S-->>Q: ⑨ PATH_RESPONSE, generation continues, no re-prefill
```
(Color key for Excalidraw: sequence diagrams do not support `classDef`; recolor ⑤ red as the error path, ②/③ blue as control and ④/⑥ green as data.)

**Production Config / Debugging**
```bash
# Is the edge actually negotiating h3? (needs curl built with HTTP/3)
curl -sI --http3 https://api.example.com/v1/stream -o /dev/null -w '%{http_version} %{time_connect} %{time_appconnect} %{time_starttransfer}\n'
# Is UDP/443 being dropped (silent fallback to TCP)?
sudo tcpdump -ni any 'udp port 443' -c 20
# Kernel UDP pressure on the gateway
nstat -az UdpRcvbufErrors UdpSndbufErrors ; sysctl net.core.rmem_max net.core.wmem_max
```
```nginx
# NGINX (1.25+) h3 listener; advertise via Alt-Svc so clients upgrade
listen 443 quic reuseport;
listen 443 ssl;
http3 on;
add_header Alt-Svc 'h3=":443"; ma=86400';
```

**Staff-Level Trade-Offs and Pitfalls**

- Wins at the lossy edge, near-zero or negative in a clean DC fabric (higher CPU per byte than kernel TCP).
- 0-RTT is replayable: never enable it for non-idempotent endpoints such as `POST /v1/chat/completions` with billing side effects.
- UDP buffer sizing and `reuseport` sharding are common production gotchas. Default `rmem_max` drops bursts silently.
- Observability gap: QUIC is encrypted in transit, so you need qlog or the proxy's own metrics, not just tcpdump.
- Load balancer must be QUIC-aware (Connection ID routing) or you will see broken migration and mid-stream resets on rebalance.

## Quiz

1. After enabling HTTP/3 on your LLM gateway, mobile p99 time-between-tokens improves but gateway CPU rises 25% and some enterprise users report generations that never start. Diagnose both and give a rollout plan.
2. Your L4 load balancer hashes on 5-tuple. QUIC users on mobile see mid-generation resets whenever carriers rebind NAT. Why, and what changes?
3. Product asks to enable 0-RTT to shave TTFT on a metered inference API. Do you? Under what constraints?

??? success "Answer key (try the quiz first)"

    1. CPU: user-space QUIC crypto and per-packet UDP overhead (enable GSO/GRO, `reuseport` sharding, offloads). Non-starts: corporate middleboxes block UDP/443 and clients must fall back. Make fallback fast (Happy-Eyeballs-style racing, Alt-Svc with short `ma` first). Roll out per cohort, mobile first, monitor fallback rate, handshake failures and CPU per Gbps. Don't force h3 only.
    2. A 5-tuple hash sends the rebound flow to a different backend, which has no connection state. Switch to Connection-ID-aware routing (QUIC-LB, Envoy/eBPF CID steering). Runner-up "stick sessions by source IP" fails exactly because the IP changes.
    3. Only for idempotent, side-effect-free endpoints (GET, cached reads). Not for billed completions: 0-RTT data is replayable by an attacker, causing duplicate charges and GPU burn. If used, add server-side idempotency keys and replay protection. TTFT is dominated by prefill and queue time, so the ~1 RTT saved is rarely worth the risk.

## Hands-on lab

**Goal:** Compare head-of-line blocking over one ordered byte stream with independent streams, and count handshake round trips.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run, except `curl --http3`, which the stock macOS curl does not support.

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/network-data-plane.py`. Read it before running and predict the output.

```python
--8<-- "network-data-plane.py"
```

### 2. Run the experiments

#### Experiment 1

**No loss.** Both finish together.

```bash
python3 labs/network-data-plane.py 99 100
```

```text
tcp (one ordered stream)     A done at 59ms  B done at 60ms  C done at 61ms
quic (independent streams)   A done at 59ms  B done at 60ms  C done at 61ms
first byte of a request: TCP+TLS1.3 300ms, QUIC 200ms
```

#### Experiment 2

**Lose packet 3 (stream A).** One stream delivers in order, so everyone waits. With QUIC only stream A waits.

```bash
python3 labs/network-data-plane.py 3 100
```

```text
tcp (one ordered stream)     A done at 153ms  B done at 153ms  C done at 153ms
quic (independent streams)   A done at 153ms  B done at 60ms  C done at 61ms
first byte of a request: TCP+TLS1.3 300ms, QUIC 200ms
```

#### Experiment 3

**Same loss on a short link.** The penalty shrinks with RTT.

```bash
python3 labs/network-data-plane.py 3 20
```

```text
tcp (one ordered stream)     A done at 33ms  B done at 33ms  C done at 33ms
quic (independent streams)   A done at 33ms  B done at 20ms  C done at 21ms
first byte of a request: TCP+TLS1.3 60ms, QUIC 40ms
```

### 3. Change it yourself

- Drop two packets from different streams.
- Model 0-RTT resumption and say which requests are unsafe to send that way.
- Change the client's IP mid-transfer and describe what a connection ID gives you.

### 4. Explain it back

1. Why does HTTP/2 over TCP still have head-of-line blocking?
2. What do your load balancers need in order to route QUIC after a client changes network?
3. Where would UDP being blocked leave your users?

### Try it on real tools (optional)

Shows which protocol a site offers. Needs a curl built with HTTP/3 for the last command (the macOS one may not be):

```bash
curl -sI https://cloudflare.com | grep -i alt-svc
curl -w "tcp=%{time_connect} tls=%{time_appconnect} total=%{time_total}\n" -so /dev/null https://cloudflare.com
curl --http3 -sI https://cloudflare.com
```
