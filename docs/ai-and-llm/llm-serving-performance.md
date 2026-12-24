# LLM Serving Performance

## Autoscaling LLM servers on queue depth

- **Source:** [Why Kubernetes Autoscaling Fails for LLMs](https://www.youtube.com/shorts/Oe4nU8wAoK8)
- **Source Claims:** CPU stays low because the work is on the GPU, and GPU utilisation looks nearly the same (busy almost all the time) at both 8 and 80 requests. Scale on the model server's waiting queue (e.g. more than 5) using KEDA. A new GPU pod takes minutes, so scale up early and down late (about 5 quiet minutes).

**Under-the-Hood Mechanics**

- KEDA feeds an external metric to an HPA; the HPA computes desired replicas from metric per replica.
- Continuous batching admits requests until KV cache or batch limits are hit; the rest wait. Waiting count and queue time are the leading signals; KV cache usage warns before preemption.
- Cold start = node provision + image pull + weight load + warmup. Each can be shortened separately.

**AI / Applied AI Production Mapping**

- Autoscale on waiting requests or queue time, keep a warm floor, and schedule pre-scaling for the morning ramp. Over capacity, shed or route to a fallback model.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  R["① requests spike"]
  V["② vLLM batch full, queue grows"]
  P["③ Prometheus scrapes queue length"]
  K["④ KEDA and HPA raise replicas"]
  N["⑤ GPU node boots"]
  W["⑥ image pull, weights, warmup"]
  S["⑦ ready replica drains queue"]
  F["minutes of growing queue: shed load"]
  R --> V --> P --> K --> N --> W --> S
  V -.-> F
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class P,K ctrl
  class R,V,N,W,S data
  class F err
```

**Production Config / Debugging**
```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata: { name: vllm }
spec:
  scaleTargetRef: { name: vllm }
  minReplicaCount: 1
  maxReplicaCount: 8
  advanced:
    horizontalPodAutoscalerConfig:
      behavior: { scaleDown: { stabilizationWindowSeconds: 300 } }
  triggers:
  - type: prometheus
    metadata:
      serverAddress: http://prometheus:9090
      query: sum(vllm:num_requests_waiting)
      threshold: "5"      # per replica
```

**Staff-Level Trade-Offs and Pitfalls**

- A low threshold buys latency with idle GPUs.
- If the metric disappears, decide what the scaler does: configure a fallback replica count.

## Speculative decoding

- **Source:** [Why AI Models Are Slow Despite Powerful GPUs](https://www.youtube.com/shorts/3p50Y08q80Q)
- **Source Claims:** Each token needs a full pass and most of the pass is moving weights (about 60 GB for 30B parameters). A small draft model guesses several tokens; the large model checks them all in one pass, keeps matches and replaces the first mismatch.

**Under-the-Hood Mechanics**

- The identical-output claim holds for greedy decoding. With sampling, rejection sampling preserves the output distribution, not the exact words. Floating point differences can also diverge.
- Gain depends on acceptance rate and draft cost. It can lose at large batch sizes, where compute rather than memory bandwidth limits.

**AI / Applied AI Production Mapping**

- Good for low-concurrency, predictable text such as code edits. Alternatives: n-gram or prompt lookup, and EAGLE-style heads.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  D["① draft proposes 6 tokens"]
  T["② target verifies all in one pass"]
  A["③ accept matching prefix"]
  C1["④ target supplies first correction"]
  L["low acceptance: slower than plain"]
  D --> T --> A --> C1
  C1 -->|"next round"| D
  A -.-> L
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class T ctrl
  class D,A,C1 data
  class L err
```

**Production Config / Debugging**
```bash
# vLLM flag syntax changes between versions; check yours
vllm serve <target> --speculative-config '{"model":"<draft>","num_speculative_tokens":5}'
curl -s localhost:8000/metrics | grep -i -E 'spec|draft'   # acceptance rate
```

**Staff-Level Trade-Offs and Pitfalls**

- The draft model uses GPU memory that could have held KV cache. Benchmark at your real concurrency.

## Prompt caching

- **Source:** [What is Prompt Caching?](https://www.youtube.com/shorts/0E8kDTW10HQ)
- **Source Claims:** The model is stateless, so the full conversation is resent. The provider keeps the KV state of the prefix and reuses it when the leading bytes are identical, charging much less for cached tokens. Default lifetime 5 minutes, with a 1-hour option. The Short says "10 to 40 times cheaper"; check the current price list, which may differ.

**Under-the-Hood Mechanics**

- Reuse is prefix-exact: any change early in the prompt invalidates everything after it.
- Writing a cache entry can cost more than a normal input token, so caching pays only with reuse inside the TTL.

**AI / Applied AI Production Mapping**

- Self-hosted equivalent: vLLM prefix caching plus cache-aware routing so a session returns to the replica that holds its blocks.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant C as Client
  participant S as Model service
  C->>S: ① full prompt, first time
  S->>S: ② compute and store prefix state
  C->>S: ③ same prefix plus new line
  S->>S: ④ prefix match, compute only the tail
  Note over C,S: failure path: TTL expired or prefix changed, full recompute
```

**Production Config / Debugging**
```python
resp = client.messages.create(
    model=MODEL, max_tokens=1024,
    system=[{"type":"text","text":STABLE_INSTRUCTIONS,"cache_control":{"type":"ephemeral"}}],
    messages=history)
print(resp.usage.cache_creation_input_tokens, resp.usage.cache_read_input_tokens)
```

**Staff-Level Trade-Offs and Pitfalls**

- Order content stable to volatile: tools, system, documents, then the turn. Alert on a falling cache-read ratio.

## Quiz

1. GPU utilisation is 98% and users report 40 s waits, but no scale-up happens. Fix the signal and the cold start.
2. Speculative decoding helped in staging and made production slower. Why?
3. Your LLM bill doubled with flat traffic after adding a "current time" line to the system prompt. Explain.

??? success "Answer key (try the quiz first)"

    1. Scale on waiting requests or queue time, not GPU utilisation. Keep warm replicas, pre-pull images and weights, pre-scale for the known peak. More utilisation alerts do not help.
    2. Higher concurrency and lower acceptance: verification consumes compute the batch needed, and the draft takes KV memory. Gate or disable by load.
    3. The changing line near the start invalidates the cached prefix on every call. Move it to the end of the prompt.
