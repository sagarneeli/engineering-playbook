# Inside the Serving GPU

## Busy GPU, slow model: context spillover

- **Source:** [Why Your LLM is Slow Despite High GPU Usage?](https://www.youtube.com/shorts/UfmG0PeMS-k)
- **Source Claims:** VRAM holds weights and the KV cache. With the context length (num_ctx) set too high, some layers or data move to system RAM and the GPU waits on PCIe. Batch size and long prefills add spikes. Set the context to what the task needs.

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
