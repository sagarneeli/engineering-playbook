# Compute, Scheduling and Model Placement

## Before you start

Basics: [containers](../foundations/containers.md), [Kubernetes from zero](../foundations/kubernetes.md) and [language models](../foundations/language-models.md).

This page moves from running containers to running a model on GPUs.

| Term | Plain meaning |
|---|---|
| Docker Compose | A tool that starts several containers on one machine from one file |
| Replica | One of several identical copies |
| Reconciliation | Repeatedly fixing the difference between wanted and actual |
| Layer | One stage of a model; data passes through them in order |
| H100 | An NVIDIA data-centre GPU with 80 GB of memory |
| NVLink | Direct high-speed wiring between GPUs |
| All-reduce | Every GPU combining its partial result with the others' |
| Activation | The numbers passed from one layer to the next |
| Kernel (GPU) | A small function run by thousands of GPU threads; not the operating system kernel |
| Driver | Software that lets the operating system use a device |
| FP32, FP16, INT8 | Ways of storing a number in 32, 16 or 8 bits |
| Calibration | Measuring the range of values before shrinking them |


## Docker Compose vs Kubernetes: single-host process graph vs. reconciliation loop

- **Source:** [Docker Compose vs Kubernetes](https://www.youtube.com/shorts/-57bxT5-ho4)
- **Source Claims:** Compose creates containers on one Docker engine with a private network and service-name DNS, and restart policies restart crashed containers, but a dead server takes everything down. Kubernetes runs across nodes, maintains a replica count, load-balances via Services, reschedules after node loss if there is room, and does rolling updates. Compose is enough if one server and some downtime are acceptable.

### Start here

Both tools run several containers from a YAML file. The difference is **what happens after they start**.

Compose says "create these". Kubernetes says "keep this true". A controller compares the wanted state with the actual state, again and again, and acts on the difference.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  D["① desired: 3 replicas"] --> C["② controller compares"]
  A["③ actual: 2 running"] --> C
  C -->|"④ create 1"| S["⑤ scheduler picks a node with room"]
  S --> A
```

| Failure | Compose | Kubernetes |
|---|---|---|
| Container crashes | Restarted by policy | Restarted |
| Whole server dies | Down until you act | Replicas recreated elsewhere |
| New version | Recreate containers | Rolling update |
| Traffic rises | Scale by hand on one box | Autoscaler across nodes |

**Choosing.** A side project or internal tool that tolerates an hour of downtime does not need a control plane you must also upgrade and secure. Note the condition on rescheduling: if the other nodes have no free GPU, the pod stays Pending.

### Going deeper

**Under-the-Hood Mechanics**

- Compose is one-shot: the CLI talks to one daemon. Nothing continuously compares desired vs. actual state beyond the engine's restart policy.
- Kubernetes controllers watch the API server, compare desired and observed state, and act. The scheduler binds pods (filter then score), kubelet drives the CRI, kube-proxy or eBPF programs Service routing.
- Node failure is detected by missed heartbeats. Pods are evicted only after a toleration timeout (default about 5 minutes), so failover is not instant.

**AI / Applied AI Production Mapping**

- A replacement model-server pod needs free GPUs; if the pool is full it stays Pending.
- Rolling updates need spare GPU capacity (maxSurge). With none, use maxSurge 0 and accept reduced capacity.
- Readiness must mean "weights loaded and warm", not "process up".

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  API["① API server: desired replicas 3"]
  CTL["② Deployment and ReplicaSet controllers"]
  SCH["③ Scheduler: filter on free GPUs, then score"]
  KL["④ kubelet then CRI starts pod"]
  RD["⑤ readiness: weights loaded and warm"]
  SVC["⑥ Service adds endpoint"]
  DEAD["Node lost: heartbeats stop"]
  PEND["Pending: no free GPU"]
  API --> CTL --> SCH --> KL --> RD --> SVC
  DEAD -.->|"eviction after toleration timeout"| CTL
  SCH -.->|"no capacity"| PEND
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class API,CTL,SCH ctrl
  class KL,RD,SVC data
  class DEAD,PEND err
```

**Production Config / Debugging**
```yaml
# GPU model server: rollout without spare GPUs
strategy:
  rollingUpdate: { maxSurge: 0, maxUnavailable: 1 }
startupProbe:   { httpGet: { path: /health, port: 8000 }, failureThreshold: 60, periodSeconds: 10 }  # up to 10 min to load weights
readinessProbe: { httpGet: { path: /health, port: 8000 }, periodSeconds: 5 }
# Why Pending?  kubectl describe pod <p> | sed -n '/Events/,$p'
```

**Staff-Level Trade-Offs and Pitfalls**

- Compose costs little to run; Kubernetes costs an operator. For a single GPU box, Compose plus a watchdog can be the right call.
- Self-healing does not create capacity. Keep headroom or priority classes for GPU pools.
- Liveness probes firing during long weight loads cause restart loops. Use startup probes.

## Multi-GPU inference: tensor vs. pipeline parallelism

- **Source:** [How Large AI Models Run Across Multiple GPUs](https://www.youtube.com/shorts/7w_S6bERWCw)
- **Source Claims:** A 200B-weight model at 2 bytes is 400 GB and does not fit one 80 GB H100. Tensor parallelism (TP) slices every layer across GPUs, which exchange results at every layer. Pipeline parallelism (PP) gives each GPU group a run of layers and passes the output once. Combine them: TP inside a server over direct GPU wires, PP across servers over the network. If a model fits one GPU, keep it there.

### Start here

A model is a stack of layers, and each layer is a large table of numbers. When the stack does not fit on one GPU you can cut it two ways.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  subgraph TP["Tensor parallel: cut across every layer"]
    direction LR
    G1["GPU 1: left half of all layers"] <-->|"exchange at every layer"| G2["GPU 2: right half"]
  end
  subgraph PP["Pipeline parallel: cut between layers"]
    direction LR
    P1["GPU 1: layers 1 to 40"] -->|"pass output once"| P2["GPU 2: layers 41 to 80"]
  end
```

| | Tensor | Pipeline |
|---|---|---|
| Communication | Very frequent, small | Once per boundary |
| Needs | Direct GPU links | An ordinary fast network is workable |
| One request's latency | Improves | Does not improve |
| Weakness | Link speed | Stages sit idle waiting |

**Worked example.** 200 billion weights × 2 bytes = 400 GB. With 80 GB cards that is at least 5 for weights alone. Since KV cache also needs room, a realistic layout is 8 GPUs as one server, or two servers of 4 with TP inside each and PP between them.

### Going deeper

**Under-the-Hood Mechanics**

- TP does collectives (all-reduce, all-gather) per layer through NCCL; NVLink vs. network latency decides the cost.
- PP sends activations only at stage boundaries, but stages idle unless micro-batches keep the pipeline full.
- KV cache grows with batch size and context, so the real fit is weights plus KV plus activation headroom.
- TP degree must divide the attention head count, so 8 is common and 6 is not.

**AI / Applied AI Production Mapping**

- vLLM exposes tensor and pipeline parallel sizes; multi-node serving needs a pod group scheduled together (LeaderWorkerSet, gang scheduling). Half a pipeline holds GPUs and serves nothing.
- One lost rank stalls the group, so the blast radius is the replica. Prefer the smallest parallelism that fits, then add replicas.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  REQ["① request tokens"]
  subgraph N1["Server 1: layers 1 to 40, TP x4"]
    A["② GPU slices compute and all-reduce per layer"]
  end
  subgraph N2["Server 2: layers 41 to 80, TP x4"]
    B["④ GPU slices compute and all-reduce per layer"]
  end
  OUT["⑤ next token sampled"]
  FAIL["One rank dies: whole group restarts"]
  REQ --> A
  A -->|"③ one activation hop over the network"| B
  B --> OUT
  OUT -->|"loop for next token"| A
  A -.-> FAIL
  B -.-> FAIL
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class REQ,OUT ctrl
  class A,B data
  class FAIL err
```

**Production Config / Debugging**
```bash
vllm serve <model> --tensor-parallel-size 4 --pipeline-parallel-size 2 \
  --max-model-len 16384 --gpu-memory-utilization 0.90   # KV cache gets what weights leave
nvidia-smi topo -m        # NV# links = NVLink; SYS/NODE = slower paths
NCCL_DEBUG=INFO           # which transport NCCL actually chose
```

**Staff-Level Trade-Offs and Pitfalls**

- Every cut adds communication; quantize first if that lets the model fit on fewer GPUs.
- TP across a slow network is the classic mistake.
- PP helps throughput under load more than single-request latency.

## The CUDA stack: kernels, libraries, runtime, driver

- **Source:** [What Is CUDA? Why GPUs Depend on it?](https://www.youtube.com/shorts/Dsnv3Qa9rJg)
- **Source Claims:** Python runs on the CPU; the GPU runs small programs called kernels. CUDA is the kernels, the libraries that hold them (e.g. cuBLAS), a runtime that launches them, and an NVIDIA driver that queues work through the OS. Data is copied to GPU memory and copied back only when needed. CUDA runs on NVIDIA GPUs only.

### Start here

Python does not do the maths. It asks a chain of layers to make the GPU do it.

| Layer | Job | Typical failure |
|---|---|---|
| Framework (PyTorch) | Decide what to compute | Wrong shapes |
| Libraries (cuBLAS, cuDNN) | Tuned kernels for common maths | Version mismatch |
| CUDA runtime | Launch kernels, manage memory | Out of memory |
| Driver | Talk to the hardware through the OS | Too old for the runtime |
| GPU | Run thousands of threads | Hardware fault |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant P as Python on CPU
  participant D as CUDA and driver
  participant G as GPU
  P->>G: ① copy weights to GPU memory
  P->>D: ② multiply these
  D->>G: ③ queue a kernel
  P->>P: ④ carry on without waiting
  G-->>P: ⑤ copy back when the value is read
```

**Why copies matter.** Weights are copied once and reused. Reading a value inside a loop (`.item()`) forces the CPU to wait and moves data each time, a common cause of a slow program on a fast card.

### Going deeper

**Under-the-Hood Mechanics**

- Launches are asynchronous. Reading a value (print, .item()) forces a sync and stalls.
- The kernel driver lives on the node; toolkit and libraries ship in the container. A newer toolkit needs a driver that supports it.
- The caching allocator can fragment, giving out-of-memory errors with memory apparently free.

**AI / Applied AI Production Mapping**

- Kubernetes exposes GPUs through the NVIDIA Container Toolkit and device plugin. One "nvidia.com/gpu" is a whole device unless MIG or time-slicing is configured.
- Low GPU utilisation is often CPU-side: tokenisation, data loading or host-device sync.
- Time-slicing has no memory isolation; MIG partitions memory and compute on supported parts.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant P as PyTorch on CPU
  participant L as cuBLAS library
  participant R as CUDA runtime
  participant D as NVIDIA kernel driver
  participant G as GPU
  P->>G: ① copy weights and inputs to device memory
  P->>L: ② matmul call
  L->>R: ③ choose kernel and launch
  R->>D: ④ submit to driver
  D->>G: ⑤ push into GPU work queue
  P->>P: ⑥ CPU keeps going, launch is async
  P->>G: ⑦ print or item forces sync and copy back
  Note over D,G: failure path: driver too old for toolkit, or device lost (Xid error in dmesg)
```

**Production Config / Debugging**
```bash
nvidia-smi                               # driver version and max supported CUDA
python -c "import torch;print(torch.version.cuda, torch.cuda.is_available())"
dmesg | grep -i xid                      # GPU faults
kubectl describe node <gpu-node> | grep -A5 'nvidia.com/gpu'
nvidia-smi dmon -s pucm                  # low util with busy CPU = host-side bottleneck
```

**Staff-Level Trade-Offs and Pitfalls**

- Pin driver/toolkit compatibility in node images and CI.
- nvidia-smi utilisation only says a kernel was running, not that the chip was well used. Use DCGM profiling metrics.
- CUDA lock-in is a capacity and procurement trade-off; alternatives have porting cost.

## Quantization: fewer bits per weight

- **Source:** [How Quantization Makes AI Models Smaller](https://www.youtube.com/shorts/JDftLfnFazU)
- **Source Claims:** An 8B model is 32 GB at 32 bits, 16 GB at 16, 8 GB at 8 and about 4 GB at 4. Integer formats map a layer range onto whole numbers and accept rounding error. Smaller models often answer faster; quality holds at 16 and 8 bits, drops at 4 on harder tasks and degrades below that. Sensitive weights can keep more bits.

### Start here

Each weight is a number, and you choose how many bits store it. Fewer bits means less memory and faster reading, at the cost of precision.

**How integer quantization works.** Take a group of weights, find the largest size, and divide the range into equal steps. Each weight becomes the number of its nearest step, plus one shared scale for the group.

With 4 bits there are only 16 steps. If one weight in the group is 12 and most are near 0, each step is large and the small ones all round to the same value.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  W["① weights in 16 bits"] --> G["② split into small blocks"]
  G --> S["③ find a scale per block"]
  S --> Q["④ store small integers plus scales"]
  Q --> E["⑤ evaluate on your own tasks"]
```

| Bits | 8B model | Expectation |
|---|---|---|
| 16 | 16 GB | Baseline |
| 8 | 8 GB | Close to baseline |
| 4 | about 4 GB | Usable, check harder tasks |

Smaller blocks contain fewer outliers, which is why per-block scales and keeping sensitive layers at higher precision help.

### Going deeper

**Under-the-Hood Mechanics**

- Decode is usually memory-bandwidth bound, so halving bytes read per token raises throughput. Prefill is compute bound and gains less.
- Methods: FP8/INT8 with activation calibration, GPTQ and AWQ for 4-bit weights, group-wise scales to limit error.
- Weight quantization does not shrink the KV cache; that is a separate setting.

**AI / Applied AI Production Mapping**

- Pick precision per workload; code and agent tool calls often need more bits than summarisation.
- Fitting on one GPU avoids the parallelism costs described under multi-GPU inference above.
- Gate on task accuracy from your own eval set.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  W["① FP16 weights"]
  CAL["② calibrate ranges on sample data"]
  Q["③ quantize: int or fp8 plus scales"]
  EV["④ eval gate on your tasks"]
  SHIP["⑤ serve: fewer bytes read per token"]
  BACK["fail: raise bits or keep sensitive layers in high precision"]
  W --> CAL --> Q --> EV
  EV -->|"pass"| SHIP
  EV -.->|"regression"| BACK
  BACK -.-> Q
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class CAL,EV ctrl
  class W,Q,SHIP data
  class BACK err
```

**Production Config / Debugging**
```bash
vllm serve <awq-model> --quantization awq --max-model-len 16384
python -c "print(8e9*0.5/1e9,'GB of weights at 4-bit')"   # then leave room for KV cache
lm_eval --model vllm --model_args pretrained=<model> --tasks gsm8k --limit 500
```

**Staff-Level Trade-Offs and Pitfalls**

- Accuracy loss is uneven: rare languages, math and long context degrade first.
- Some quantized kernels are slower on some GPUs; measure.
- Mixing quantized and full-precision replicas behind one endpoint gives inconsistent answers.

## Quiz

1. A 70B FP16 model (about 140 GB of weights) must serve 16k context on 2×80 GB GPUs. It OOMs under load. Rank: (A) tensor parallel 2, (B) 8-bit quantization, (C) add a node with pipeline parallelism, (D) lower gpu-memory-utilization.
2. A multi-node replica shows 3× the time-per-token after moving to new nodes. What do you check first?
3. A new model version rollout on a full GPU pool hangs with pods Pending. Fix it without buying hardware.

??? success "Answer key (try the quiz first)"

    1. **(B) first.** 140 GB of weights in 160 GB leaves almost no KV room, so (A) alone still OOMs. 8-bit (about 70 GB) with TP 2 leaves cache room; gate on an eval. (C) works but adds hardware and network hops. (D) shrinks the budget and makes it worse.
    2. The interconnect: whether TP ended up crossing the network (nvidia-smi topo, NCCL transport logs, placement labels). Bigger GPUs don't fix a topology fault.
    3. Set maxSurge 0 and maxUnavailable 1 so old pods free GPUs first, keeping enough remaining capacity, or preempt batch work with priority classes. Longer timeouts change nothing.

## Hands-on lab

**Goal:** Compare a restart loop with reconciliation, place a model across GPUs, and quantize weights.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). 

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/compute-scheduling-and-model-placement.py`. Read it before running and predict the output.

```python
--8<-- "compute-scheduling-and-model-placement.py"
```

### 2. Run the experiments

#### Experiment 1

**Single host model.** Nothing replaces work from a dead host.

```bash
python3 labs/compute-scheduling-and-model-placement.py reconcile compose
```

```text
compose: after losing n1, running = ['web-3']
```

#### Experiment 2

**Desired state.** Replicas are recreated elsewhere.

```bash
python3 labs/compute-scheduling-and-model-placement.py reconcile kubernetes
```

```text
kubernetes: after losing n1, running = ['web-3', 'web-new-0', 'web-new-1']
```

#### Experiment 3

**Tensor parallelism.**

```bash
python3 labs/compute-scheduling-and-model-placement.py place tensor
```

```text
tensor x2: 70 GB per GPU, 80 all-reduces per token, needs a fast link
```

#### Experiment 4

**Pipeline parallelism.**

```bash
python3 labs/compute-scheduling-and-model-placement.py place pipeline
```

```text
pipeline x2: 70 GB per GPU, 1 activation hop per token, stages wait on each other
```

#### Experiment 5

**8-bit.**

```bash
python3 labs/compute-scheduling-and-model-placement.py quantize 8
```

```text
 8 bits: 8B-parameter model = 8 GB, mean error = 0.0235
```

#### Experiment 6

**4-bit.** Half the memory, far more error. The single outlier sets the scale.

```bash
python3 labs/compute-scheduling-and-model-placement.py quantize 4
```

```text
 4 bits: 8B-parameter model = 4 GB, mean error = 0.4269
```

### 3. Change it yourself

- Remove the outlier and rerun 4 bits. Then use one scale per block of 64 values.
- Give `reconcile` a capacity per node and leave pods Pending.
- Run `ollama show qwen2.5:3b` and find the quantization of the model you use.

### 4. Explain it back

1. When must you split a model, and when should you replicate it?
2. Which layer of the CUDA stack fails when the driver is too old?
3. Why do you need an evaluation gate after quantizing?
