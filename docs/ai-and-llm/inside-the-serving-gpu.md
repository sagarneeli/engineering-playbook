# Inside the Serving GPU

## Before you start

Basics: [language models](../foundations/language-models.md).

**Serving** a model means keeping it loaded and answering requests.

| Term | Plain meaning |
|---|---|
| VRAM | Memory on the GPU card: fast but small |
| System RAM | The computer's main memory, slower to reach from the GPU |
| Weights | The model's numbers, loaded once |
| KV cache | Notes on earlier tokens, one set per conversation |
| num_ctx | Ollama's setting for context length |
| Ollama and llama.cpp | Tools for running models on your own computer |
| vLLM | A server built to handle many users at once |
| Fragmentation | Free memory scattered in pieces too awkward to use |
| Paging | Splitting memory into equal blocks handed out as needed |
| Preemption | Pausing one request to free memory for others |
| Core | A unit that executes instructions |


## Busy GPU, slow model: context spillover

- **Source:** [Why Your LLM is Slow Despite High GPU Usage?](https://www.youtube.com/shorts/UfmG0PeMS-k)
- **Source Claims:** VRAM holds weights and the KV cache. With the context length (num_ctx) set too high, some layers or data move to system RAM and the GPU waits on PCIe. Batch size and long prefills add spikes. Set the context to what the task needs.

### Start here

A GPU has its own fast memory (VRAM). Two main things live there: the **weights**, which are fixed, and the **KV cache**, the model's working notes on every token so far, which grows with context length.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  V["GPU memory"] --> W["① weights: fixed"]
  V --> K["② KV cache: grows with context and users"]
  K -->|"③ does not fit"| R["④ part moves to system RAM"]
  R --> P["⑤ every token waits on the slower PCIe bus"]
```

**Why "busy" and "slow" happen together.** The utilisation figure means a kernel was running at that moment, not that it was running well. A GPU waiting on memory transfers can still report busy.

| Symptom | Check |
|---|---|
| Fast with short prompts, slow with long | Context setting and KV size |
| Slow from the start | Weights partly on CPU |
| Occasional spikes | Long prompts being processed, large batches |

**Fix in order:** lower the context setting to what you need, use a smaller or quantized model, then buy more memory.

### Going deeper

**Under-the-Hood Mechanics**

- In Ollama or llama.cpp, the split of layers between GPU and CPU is decided at load from the memory estimate; a bigger context leaves less room for layers.
- The Short says the NVIDIA driver slows down instead of crashing. That shared-memory fallback is a Windows driver behaviour; on Linux expect an out-of-memory error.
- CPU-offloaded layers run at host memory bandwidth, so a few layers can dominate latency.

**AI / Applied AI Production Mapping**

- In production vLLM, the equivalent symptom is preemption when KV blocks run out, not silent offload.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  W["① weights in VRAM"]
  KV["② KV cache grows with context"]
  F["③ VRAM full"]
  CPU["④ layers placed in system RAM"]
  G["⑤ GPU waits on PCIe"]
  W --> F
  KV --> F
  F --> CPU --> G
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class F ctrl
  class W,KV data
  class CPU,G err
```

**Production Config / Debugging**
```bash
ollama ps                      # PROCESSOR column shows the CPU/GPU split
nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv
# Modelfile:  PARAMETER num_ctx 8192
```

**Staff-Level Trade-Offs and Pitfalls**

- Long context costs speed and memory. Size it from measured prompt lengths.

## vLLM and PagedAttention

- **Source:** [How the vLLM inference engine works?](https://www.youtube.com/shorts/5Y_JM6C9xOA)
- **Source Claims:** Inference engines serve the same model at different speeds. KV cache management is the key: earlier systems wasted up to 60 to 80% of that memory to fragmentation and over-allocation. vLLM pages the KV cache like virtual memory, which serves more requests at once. llama.cpp and TensorRT-LLM optimise for other goals.

### Start here

Many users share one GPU, and each needs a KV cache that grows as their answer grows. Reserving the maximum for everyone wastes most of it: a 200 token chat holds room for 4,000.

vLLM borrows the operating system's trick: **paging**. Memory is cut into small blocks, and a sequence gets a new block only when it needs one. The blocks need not be next to each other.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  S["① sequence asks for next token"] --> T["② block table: which blocks are mine"]
  T --> F{"③ current block full?"}
  F -->|"yes"| A["④ take a free block from the pool"]
  F -->|"no"| W["⑤ write into it"]
  A --> W
```

| Problem | Effect of paging |
|---|---|
| Over-reservation | Only the last block is partly empty |
| Fragmentation | Any free block fits |
| Shared system prompt | Sequences can point to the same blocks |

When blocks run out, a request is paused and resumed later, which shows up as latency rather than a crash.

### Going deeper

**Under-the-Hood Mechanics**

- KV cache is allocated in fixed blocks as sequences grow, with a block table per request, instead of reserving the maximum length up front.
- Continuous batching adds and removes requests each step. When blocks run out, requests are preempted and recomputed or swapped.
- Blocks can be shared, which enables prefix caching.

**AI / Applied AI Production Mapping**

- Tune memory fraction, maximum length and concurrent sequences against TTFT and time per token.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  S["① scheduler picks running and waiting requests"]
  T["② block table per request"]
  P["③ physical KV blocks"]
  STEP["④ one batched model step"]
  X["out of blocks: preempt"]
  S --> T --> P --> STEP
  STEP -->|"next iteration"| S
  P -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class S ctrl
  class T,P,STEP data
  class X err
```

**Production Config / Debugging**
```bash
vllm serve <model> --max-model-len 16384 --max-num-seqs 128 --gpu-memory-utilization 0.90
curl -s localhost:8000/metrics | grep -E 'kv_cache|gpu_cache|preempt|waiting'
```

**Staff-Level Trade-Offs and Pitfalls**

- Larger batches raise throughput and worsen per-token latency.

## CPU vs GPU layout

- **Source:** [Why CPUs and GPUs Are So Different?](https://www.youtube.com/shorts/xTrgRWaXzrc)
- **Source Claims:** Same transistors, different layout: CPU cores each carry their own control logic and cache; GPUs share them across large groups of cores running similar instructions, which draws much more power and needs heavy cooling.

### Start here

A CPU is built to finish **one complicated thing quickly**. A GPU is built to finish **thousands of simple things at once**.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  subgraph C["CPU: few powerful cores"]
    direction LR
    C1["core with own control and cache"] --- C2["core with own control and cache"]
  end
  subgraph G["GPU: many simple cores"]
    direction LR
    CT["shared control"] --> U["hundreds of arithmetic units doing the same step"]
  end
```

| | CPU | GPU |
|---|---|---|
| Good at | Branches, varied logic | Same operation on much data |
| Memory | Large, lower bandwidth | Smaller, very high bandwidth |
| In model serving | Tokenizing, routing, safety checks | Matrix multiplication |

A matrix multiply is millions of independent small sums, the ideal GPU job. Parsing JSON is a chain where each step depends on the last, so it stays on the CPU.

### Going deeper

**Under-the-Hood Mechanics**

- GPU threads execute in lockstep groups; divergent branches waste lanes.
- Power and thermal limits reduce clocks, so identical cards can perform differently.

**AI / Applied AI Production Mapping**

- Keep tokenisation, retrieval and orchestration on CPU; batch work so GPU lanes stay full.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  C1["CPU: few cores, own control and cache"]
  G1["GPU: shared control, many lanes"]
  H["heat: clocks throttle"]
  W["① parallel matrix work"]
  W --> G1
  W -.->|"poor fit"| C1
  G1 -.-> H
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class W ctrl
  class C1,G1 data
  class H err
```

**Production Config / Debugging**
```bash
nvidia-smi -q -d PERFORMANCE,TEMPERATURE,POWER   # look for active throttle reasons
```

**Staff-Level Trade-Offs and Pitfalls**

- Rack power and cooling, not card count, often limit a GPU fleet.

## Quiz

1. After raising the context limit, a local model is 3x slower with the GPU still busy. Diagnose.
2. vLLM p99 spikes under load and logs preemptions. What are your options?
3. One node in an identical GPU pool is 30% slower. What do you check?

??? success "Answer key (try the quiz first)"

    1. Check the CPU/GPU split; the context pushed layers to host RAM. Lower context, quantize or use a bigger GPU. A faster GPU with the same VRAM does not fix it.
    2. Cap concurrency or maximum length, raise the memory fraction carefully, quantize, or add replicas. Longer timeouts hide the recomputation.
    3. Throttle reasons, temperature, power cap, PCIe or NVLink state, driver version. Then cordon it.

## Hands-on lab

**Goal:** Size a KV cache, waste memory the way naive preallocation does, and see why batching suits a GPU.

**Needs:** Python 3.10+. The model experiments also need [Ollama](https://ollama.com) running with `ollama pull qwen2.5:3b` (about 1.9 GB). **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). 

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/inside-the-serving-gpu.py`. Read it before running and predict the output.

```python
--8<-- "inside-the-serving-gpu.py"
```

### 2. Run the experiments

#### Experiment 1

**KV cache at 4k context.**

```bash
python3 labs/inside-the-serving-gpu.py kv 4096
```

```text
context   4,096: KV cache 0.54 GB per sequence
```

#### Experiment 2

**At 128k.** Compare with the 16 GB the FP16 weights of an 8B model need.

```bash
python3 labs/inside-the-serving-gpu.py kv 131072
```

```text
context 131,072: KV cache 17.18 GB per sequence
```

#### Experiment 3

**Reserve the maximum for every request.**

```bash
python3 labs/inside-the-serving-gpu.py paged 0
```

```text
preallocate max :  24 sequences fit, 9% of reserved memory holds tokens
```

#### Experiment 4

**PagedAttention-style blocks.** Same memory, many more sequences.

```bash
python3 labs/inside-the-serving-gpu.py paged 16
```

```text
blocks of 16    : 252 sequences fit, 98% of reserved memory holds tokens
```

#### Experiment 5

**No batching.**

```bash
python3 labs/inside-the-serving-gpu.py batch 1
```

```text
batch   1:  20.5 ms per token for each user,     49 tokens/s total
```

#### Experiment 6

**Batch of 64.** Each user waits longer per token; total throughput rises many times.

```bash
python3 labs/inside-the-serving-gpu.py batch 64
```

```text
batch  64:  52.0 ms per token for each user,   1231 tokens/s total
```

#### Experiment 7

**Real model.** Your tokens per second. While it runs, `ollama ps` shows the CPU/GPU split.

```bash
python3 labs/inside-the-serving-gpu.py real
```

```text
generated 60 tokens at 18.7 tokens/s
```

### 3. Change it yourself

- Set `num_ctx` to 32768 in `real` and check `ollama ps` again. Did memory or speed change?
- Use block sizes 1 and 512 in `paged` and explain the trade-off.
- Halve `bytes_per` (8-bit KV cache) and recompute.

### 4. Explain it back

1. Why does the KV cache grow with both context and concurrency?
2. What does vLLM do when blocks run out?
3. Why is token generation bound by memory bandwidth at batch size 1?
