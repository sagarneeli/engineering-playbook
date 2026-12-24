# Observability

## Distributed tracing

- **Source:** [How Distributed Tracing Works Across Microservices in Kubernetes](https://www.youtube.com/shorts/nzg8KxL5ftI)
- **Source Claims:** Each service records spans with a shared trace ID, instrumented with OpenTelemetry. A Collector DaemonSet batches and tags them, Tempo stores them in object storage, Grafana shows the timeline.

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
