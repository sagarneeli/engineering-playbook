# Observability

## Before you start

Basics: [networking](../foundations/networking.md) and [containers](../foundations/containers.md).

**Observability** means working out what a system is doing from the outside.

| Term | Plain meaning |
|---|---|
| Log, metric, trace | A written event; a number over time; the path of one request |
| Span | One timed step in a trace |
| Trace ID and context propagation | The shared label, passed along with each call |
| Instrumentation | Code that records these |
| OpenTelemetry and Collector | The common standard, and the program that receives and forwards the data |
| Tempo and Grafana | Where traces are stored, and where you view them |
| Kernel hook | A point in the kernel where a program can attach |
| Verifier | The kernel's safety check before running your eBPF program |
| Cilium and Falco | eBPF tools for networking and for spotting suspicious behaviour |


## Distributed tracing

- **Source:** [How Distributed Tracing Works Across Microservices in Kubernetes](https://www.youtube.com/shorts/nzg8KxL5ftI)
- **Source Claims:** Each service records spans with a shared trace ID, instrumented with OpenTelemetry. A Collector DaemonSet batches and tags them, Tempo stores them in object storage, Grafana shows the timeline.

### Start here

One request crosses ten services and takes 3 seconds. Logs from each tell you what happened locally, not where the time went. **Tracing** links them.

Each unit of work is a **span** with a start, a duration and a parent. All spans of one request share a **trace ID**, passed along in a header.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  A["gateway 3000 ms"] --> B["auth 40 ms"]
  A --> C["retriever 400 ms"]
  A --> D["model call 2500 ms"]
  C --> E["vector database 350 ms"]
```

| Stage | Component | Job |
|---|---|---|
| Create spans | OpenTelemetry SDK | Instrument code |
| Receive | Collector | Batch, tag, filter |
| Store | Tempo | Cheap object storage |
| View | Grafana | Timeline |

**Sampling.** Keeping every trace is costly. Keeping 1% at random loses the rare slow ones. Deciding after the request finishes lets you keep all errors and slow requests.

### Going deeper

**Under-the-Hood Mechanics**

- Context travels in the W3C traceparent header; one service that drops it breaks the trace, as do queues unless you carry it in message metadata.
- Head sampling is cheap; tail sampling keeps slow and failed traces but needs all spans of a trace at one collector.

**AI / Applied AI Production Mapping**

- Span per stage: retrieval, rerank, prompt build, queue wait, time to first token, generation, each tool call. Record token counts; treat prompt text as sensitive.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  S["① services emit spans"]
  C1["② collector per node"]
  T["③ Tempo to object storage"]
  G["④ Grafana timeline"]
  X["header dropped: broken trace"]
  S --> C1 --> T --> G
  S -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class C1 ctrl
  class S,T,G data
  class X err
```

**Production Config / Debugging**
```python
with tracer.start_as_current_span("retrieve") as sp:
    docs = search(q)
    sp.set_attribute("rag.doc_count", len(docs))
```

**Staff-Level Trade-Offs and Pitfalls**

- A trace shows where time went, not why.

## eBPF

- **Source:** [eBPF Explained in 3 minutes](https://www.youtube.com/shorts/h2b1N55CNeI)
- **Source Claims:** Small programs run in the kernel at hook points after a verifier checks them, avoiding per-packet copies to user space and the risk of kernel modules. Cilium uses it for networking and policy, Falco for syscall-based detection.

### Start here

You want to see or control what the kernel does, without rebuilding it or risking a crash from a kernel module. **eBPF** runs small programs inside the kernel after a **verifier** proves they are safe to run.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  P["① write a small program"] --> V{"② verifier: bounded, safe memory?"}
  V -->|"no"| X["rejected"]
  V -->|"yes"| H["③ attach to a hook: packet, system call, function"]
  H --> M["④ counts go into a map"] --> U["⑤ user tool reads the map"]
```

| Approach | Safety | Overhead |
|---|---|---|
| Copy data to user space | Safe | High |
| Kernel module | Can crash the machine | Low |
| eBPF | Verified | Low |

It sees system calls and packets, so it needs no code changes. It does not know your business meaning, such as which customer or prompt a request served. Use it with tracing, not instead of it.

### Going deeper

**Under-the-Hood Mechanics**

- Maps share data with user space. XDP can drop packets before the stack ([early kernel drop](../networking-and-delivery/edge-and-blast-radius-control.md)).
- Availability of features depends on kernel version, and loading needs elevated privileges.

**AI / Applied AI Production Mapping**

- Useful for watching agent sandboxes (unexpected exec or egress) and profiling host-side stalls. It does not see inside GPU kernels.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  P["① program"]
  V["② verifier"]
  H["③ attach to hook"]
  M["④ maps"]
  U["⑤ user-space agent"]
  R["rejected"]
  P --> V --> H --> M --> U
  V -.-> R
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class V ctrl
  class P,H,M,U data
  class R err
```

**Production Config / Debugging**
```bash
bpftool prog show
bpftrace -e 'tracepoint:syscalls:sys_enter_execve { printf("%s %s\n", comm, str(args->filename)); }'
```

**Staff-Level Trade-Offs and Pitfalls**

- The agent loading programs is highly privileged; restrict it.

## Quiz

1. Traces stop at the queue between API and workers. Fix?
2. p99 is slow but sampled traces look fine. Why?
3. How would you detect an agent sandbox making unexpected outbound connections?

??? success "Answer key (try the quiz first)"

    1. Put traceparent in message headers and extract it in the worker.
    2. Head sampling drops rare slow requests. Use tail sampling or keep all slow and error traces.
    3. eBPF connect and exec hooks (Falco or Cilium) plus default-deny egress. Detection alone does not stop the connection.

## Hands-on lab

**Goal:** Build a tracer by hand, break a trace by dropping one header, and find the slow span.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28, kind 0.33; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/observability.py`. Read it before running and predict the output.

```python
--8<-- "observability.py"
```

### 2. Run the experiments

#### Experiment 1

**Healthy trace.** One ID, a tree. Find the span that owns most of the time.

```bash
python3 labs/observability.py 
```

```text
trace 9a6273
  gateway      252 ms
    auth          11 ms
    retriever    150 ms
      vectordb     125 ms
    llm           85 ms
```

#### Experiment 2

**Dropped header.** The retriever does not receive the context, so it starts a second trace.

```bash
python3 labs/observability.py retriever
```

```text
trace 5031c5
  gateway      247 ms
    auth          10 ms
    llm           82 ms
trace c6ccf3
  retriever    149 ms
    vectordb     125 ms
```

### 3. Change it yourself

- Call `auth` and `retriever` in parallel with threads. How does the total change?
- Print each span's self time (its own time minus its children).
- Keep only traces slower than 200 ms (tail sampling).

### 4. Explain it back

1. Which header does W3C Trace Context use?
2. Why does a queue between services often break traces?
3. eBPF sees requests without code changes. What can it not know about your application?

### Try it on real tools (optional)

eBPF needs a Linux kernel, so on a Mac run it inside a Linux VM or a privileged container, which may not work on every Docker setup:

```bash
docker run --rm --privileged --pid=host ubuntu:24.04 bash -c "mount -t debugfs none /sys/kernel/debug; mount -t tracefs none /sys/kernel/tracing; apt-get update -qq && apt-get install -y -qq bpftrace >/dev/null && bpftrace -e 'tracepoint:syscalls:sys_enter_openat { @[comm] = count(); } interval:s:5 { exit(); }'"
```
