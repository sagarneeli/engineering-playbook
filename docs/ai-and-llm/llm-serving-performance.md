# LLM Serving Performance

## Before you start

Basics: [language models](../foundations/language-models.md) and [Kubernetes from zero](../foundations/kubernetes.md).

| Term | Plain meaning |
|---|---|
| Autoscaling | Adding and removing copies automatically |
| Metric | A number measured over time |
| Prometheus | A tool that collects metrics |
| Queue depth | Requests waiting to be handled |
| Draft model | A small model that guesses ahead for a large one |
| Acceptance rate | Share of guesses the large model keeps |
| Greedy decoding | Always taking the most likely token |
| Forward pass | One full run of the data through the model |
| Stateless | Remembers nothing between requests |
| Prefix | The unchanged beginning of a prompt |
| Cache hit | Finding saved work you can reuse |


## Autoscaling LLM servers on queue depth

- **Source:** [Why Kubernetes Autoscaling Fails for LLMs](https://www.youtube.com/shorts/Oe4nU8wAoK8)
- **Source Claims:** CPU stays low because the work is on the GPU, and GPU utilisation looks nearly the same (busy almost all the time) at both 8 and 80 requests. Scale on the model server's waiting queue (e.g. more than 5) using KEDA. A new GPU pod takes minutes, so scale up early and down late (about 5 quiet minutes).

### Start here

Autoscaling needs a number that rises **in proportion to how far behind you are**. CPU is low because the GPU does the work. GPU utilisation is already near full at light load thanks to batching. The count of **waiting requests** is the number that keeps growing.

| Signal | At 8 requests | At 80 requests | Useful? |
|---|---|---|---|
| CPU | Low | Low | No |
| GPU busy | High | High | No |
| Queue length | Zero | Large | Yes |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  M["① model server exposes waiting count"] --> P["② Prometheus scrapes"] --> K["③ KEDA compares with target"]
  K -->|"④ add replicas"| N["⑤ node, image, weights: minutes"]
  N --> R["⑥ ready, queue drains"]
```

**Because step ⑤ is slow**, the threshold must be low enough to act before users feel it, and scale-down must be patient so a short lull does not remove capacity you will want back in a minute.

### Going deeper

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

### Start here

To produce one token, the GPU reads all the weights from memory. The read dominates, and it costs about the same whether it checks one token or five.

So let a cheap **draft model** guess ahead and have the big model verify all guesses in one read.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant D as Small draft model
  participant T as Large model
  D->>T: ① propose: the cat sat on
  T->>T: ② one pass checks all four
  T-->>D: ③ keep "the cat sat", replace "on" with "down"
  D->>T: ④ continue from there
```

| Acceptance rate | Result |
|---|---|
| High (predictable text, code) | Several tokens per pass |
| Low (surprising text) | Extra draft work for little gain |

The check is what keeps quality: with greedy decoding the output matches the large model alone. With sampling, a proper acceptance rule keeps the same probability distribution. Both models need memory, so it is a latency tool, not a memory saver.

### Going deeper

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

### Start here

Each request resends the whole conversation, so the server processes the same instructions repeatedly. **Prompt caching** saves the computed state for a prefix and skips that work next time.

The match is on leading bytes. One changed character early on and everything after it is recomputed.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  A["① tools and system prompt: stable"] --> B["② documents: stable"] --> C["③ conversation: grows"] --> D["④ new question: changes"]
  A -.->|"cache reused up to the first change"| C
```

| Do | Avoid at the top |
|---|---|
| Put fixed content first | Timestamps |
| Append new turns | Per-request IDs |
| Keep tool order constant | Reordered JSON keys |

**Worked example.** With a 20,000 token fixed prefix and a 200 token question, a cache hit means processing about 200 fresh tokens. Writing to the cache can cost more than normal input, so it pays off when the prefix is reused before it expires.

### Going deeper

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

## Hands-on lab

**Goal:** Autoscale on the right signal, reason about speculative decoding, and measure prompt caching.

**Needs:** Python 3.10+. The model experiments also need [Ollama](https://ollama.com) running with `ollama pull qwen2.5:3b` (about 1.9 GB). **Time:** about 40 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). 

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/llm-serving-performance.py`. Read it before running and predict the output.

```python
--8<-- "llm-serving-performance.py"
```

### 2. Run the experiments

#### Experiment 1

**Scale on GPU busy.** It reads 100% whether you are slightly or badly behind, so it adds one replica at a time.

```bash
python3 labs/llm-serving-performance.py autoscale gpu
```

```text
scale on gpu: peak queue=500, final queue=0, replicas=6
```

#### Experiment 2

**Scale on queue depth.**

```bash
python3 labs/llm-serving-performance.py autoscale queue
```

```text
scale on queue: peak queue=400, final queue=0, replicas=8
```

#### Experiment 3

**Good draft model.**

```bash
python3 labs/llm-serving-performance.py speculate 0.9
```

```text
acceptance 90%: 4.10 tokens per large-model pass
```

#### Experiment 4

**Poor draft model.** Barely better than one token per pass, and drafting is not free.

```bash
python3 labs/llm-serving-performance.py speculate 0.2
```

```text
acceptance 20%: 1.22 tokens per large-model pass
```

#### Experiment 5

**Prompt caching on a real model.** Compare the three timings. Putting a timestamp first destroys the reuse.

```bash
python3 labs/llm-serving-performance.py cache
```

```text
first call      prompt processing   6.32s
same prefix     prompt processing   0.07s
changed prefix  prompt processing   5.91s
```

### 3. Change it yourself

- Change model load time from 15 to 120 ticks. What helps now?
- Find the acceptance rate below which speculation loses, if each pass costs 1.2x a normal one.
- Move the timestamp to the end of the prompt and rerun `cache`.

### 4. Explain it back

1. Why is GPU utilisation a poor autoscaling signal?
2. Why does greedy speculative decoding give the same output as the large model alone?
3. What makes a prefix cacheable?
