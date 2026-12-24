# Health, Resources and Rollouts

## Before you start

Basics: [Kubernetes from zero](../foundations/kubernetes.md).

A **container** runs your app. The **kubelet**, the agent on each node, watches it and needs a way to know whether it is all right.

| Term | Plain meaning |
|---|---|
| Probe | A check the kubelet runs repeatedly, such as calling a web address on your app |
| Liveness probe | "Should I restart you?" |
| Readiness probe | "Should I send you traffic?" |
| Service endpoints | The list of pods currently receiving a Service's traffic |
| Exit code | A number a process leaves behind when it ends; 0 means success |
| Signal | A message from the kernel to a process. SIGTERM asks it to stop; SIGKILL stops it with no say |
| OOM | Out of memory. The kernel's OOM killer ends a process to free memory |
| CPU units | `1` is one core; `100m` is a tenth of a core |
| Mi | Mebibyte, about a million bytes |
| Request and limit | What is reserved for a pod, and the most it may use |
| Throttling | Being paused for part of each time slice for using too much CPU |
| Rollout | Replacing the old version of an app with a new one |
| Canary | A small first share of traffic sent to the new version, to catch problems early |
| Ingress or service mesh | Layers that route web traffic and can split it by percentage |

**How it fits:** you declare probes and requests in the Deployment manifest. The scheduler uses requests to choose a node, the kubelet enforces limits and runs probes, and failing probes change who gets traffic.


## Liveness vs readiness

- **Source:** [Kubernetes Liveness vs Readiness Probes, Done Right!](https://www.youtube.com/shorts/oM5-knpFPw4)
- **Source Claims:** A liveness handler that queries the database turns a slow database into a restart cascade across all pods. Liveness should only answer "is the process able to reply"; readiness checks dependencies and removes the pod from traffic without killing it.

### Start here

Kubernetes asks your app two different questions.

| Probe | Question | On failure |
|---|---|---|
| Liveness | Are you stuck? | Restart the container |
| Readiness | Can you take traffic now? | Stop sending requests |
| Startup | Have you finished booting? | Hold the other probes |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  DB["database slows down"] --> B["liveness checks database: all pods fail"] --> R["all restart"] --> S["reconnect storm, database worse"]
  DB --> G["readiness checks database"] --> O["pods leave traffic, stay alive"] --> Back["return when it recovers"]
```

Restarting only helps if the problem is **inside this process**. If a model takes two minutes to load, use a startup probe; a short liveness delay would kill it forever.

### Going deeper

**Under-the-Hood Mechanics**

- Kubelet runs probes; repeated liveness failures restart the container, readiness failures remove it from EndpointSlices. Startup probes hold off liveness during slow boot.
- If every pod fails readiness on a shared dependency, there are no endpoints at all. Decide whether degraded service beats none.

**AI / Applied AI Production Mapping**

- A model server busy with a long batch can miss a tight probe timeout. Restarting it costs minutes of weight loading.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  K1["① kubelet"]
  L["② /health: process only"]
  R["③ /ready: dependencies"]
  RS["restart container"]
  OUT["remove from endpoints"]
  K1 --> L
  K1 --> R
  L -.->|"fails"| RS
  R -.->|"fails"| OUT
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class K1 ctrl
  class L,R data
  class RS,OUT err
```

**Production Config / Debugging**
```yaml
startupProbe:   { httpGet: { path: /health, port: 8000 }, failureThreshold: 60, periodSeconds: 10 }
livenessProbe:  { httpGet: { path: /health, port: 8000 }, timeoutSeconds: 5, failureThreshold: 6 }
readinessProbe: { httpGet: { path: /ready,  port: 8000 }, periodSeconds: 5 }
```

**Staff-Level Trade-Offs and Pitfalls**

- Liveness is for states only a restart can fix.

## Exit code 137 and OOM

- **Source:** [Docker Exit Code 137 Explained in 2 Minutes](https://www.youtube.com/shorts/c5aB_QOnwN8)
- **Source Claims:** 137 is 128 + 9 (SIGKILL). Senders include the kernel OOM killer, a stop timeout, an orchestrator or a person. Check OOMKilled and kernel logs. 143 is SIGTERM, 139 a segfault.

### Start here

When a process ends, the exit code says how. Codes above 128 mean "killed by signal (code minus 128)".

| Code | Signal | Meaning |
|---|---|---|
| 137 | 9 SIGKILL | Forced kill, no chance to clean up |
| 143 | 15 SIGTERM | Polite request to stop |
| 139 | 11 SIGSEGV | Crash on bad memory access |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  E["exit 137"] --> O{"OOMKilled true?"}
  O -->|"yes"| M["memory limit: find leak or raise limit"]
  O -->|"no"| S{"was it stopping?"}
  S -->|"yes"| T["ignored SIGTERM past the grace period"]
  S -->|"no"| N["node pressure, or someone killed it: check events and kernel log"]
```

A common cause of the second path: a shell script is process 1 and does not pass SIGTERM to the app.

### Going deeper

**Under-the-Hood Mechanics**

- A container memory limit is a cgroup limit; exceeding it triggers the cgroup OOM killer even with free node memory. Node pressure eviction is a different path.
- PID 1 that ignores SIGTERM gets SIGKILL after the grace period.

**AI / Applied AI Production Mapping**

- Model loading can spike host RAM above steady state. GPU out-of-memory is a different error and does not show as 137 by itself.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  E["① exit 137"]
  O["② OOMKilled true?"]
  M["memory limit or leak"]
  S["③ events: stop timeout or manual kill"]
  E --> O
  O -->|"yes"| M
  O -->|"no"| S
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class O ctrl
  class E,S data
  class M err
```

**Production Config / Debugging**
```bash
kubectl describe pod <p> | grep -A6 'Last State'
kubectl get events --sort-by=.lastTimestamp | tail
dmesg -T | grep -i -E 'oom|killed process'
```

**Staff-Level Trade-Offs and Pitfalls**

- Raising the limit without finding the growth only delays the kill.

## Requests and limits

- **Source:** [Setting Resource Limits for Pods in Kubernetes](https://www.youtube.com/shorts/DIRw560rnrQ)
- **Source Claims:** A hands-on lab: a pod with memory request 15Mi and limit 20Mi, CPU request and limit 100m, applied with kubectl.

### Start here

Two numbers per resource. The **request** is what the scheduler reserves. The **limit** is the ceiling enforced while running.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  S["① scheduler: sum of requests fits on node?"] --> P["② pod placed"]
  P --> C["CPU over limit: slowed down"]
  P --> M["memory over limit: killed"]
```

| In the lab's pod | Meaning |
|---|---|
| Memory request 15Mi | Reserved for placement |
| Memory limit 20Mi | Killed above this |
| CPU 100m | One tenth of a core |

CPU can be shared by time, so excess is throttled. Memory cannot be taken back, so excess means a kill. Request too little and nodes get overfilled; request too much and you pay for idle machines. Measure real use and set from that.

### Going deeper

**Under-the-Hood Mechanics**

- Requests drive scheduling; limits are enforced by cgroups. CPU over limit is throttled, memory over limit is killed.
- QoS class (Guaranteed, Burstable, BestEffort) influences eviction order.

**AI / Applied AI Production Mapping**

- GPUs are requested as whole extended resources. CPU limits that throttle tokenisation raise TTFT.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  P["① pod spec"]
  S["② scheduler fits requests"]
  C1["③ cgroup enforces limits"]
  T["CPU: throttled"]
  X["memory: OOM killed"]
  P --> S --> C1
  C1 -.-> T
  C1 -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class S ctrl
  class P,C1 data
  class T,X err
```

**Production Config / Debugging**
```bash
kubectl get pod <p> -o jsonpath='{.status.qosClass}'
kubectl exec <p> -- cat /sys/fs/cgroup/cpu.stat     # nr_throttled, cgroup v2
```

**Staff-Level Trade-Offs and Pitfalls**

- Set memory requests equal to limits for critical pods; be careful with tight CPU limits.

## Canary releases

- **Source:** [Canary Deployment in Kubernetes Explained](https://www.youtube.com/shorts/HTe2_uIWSuY)
- **Source Claims:** One v2 pod beside ten v1 gets about 9% of traffic; for exact weights use ingress or a mesh. Compare canary to stable, not to absolute numbers, ramp 1, 5, 20, 30, and automate with Argo Rollouts. It only catches what metrics see.

### Start here

Instead of switching everyone to a new version, send a few first and compare. If it is bad, only those few were hurt.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  S1["① 1%"] --> C{"② canary as good as stable?"}
  C -->|"no"| RB["roll back to 0%"]
  C -->|"yes"| S2["③ 5%"] --> S3["④ 20%"] --> S4["⑤ 30%"] --> F["⑥ 100%"]
```

**Why compare with stable.** An error rate of 2% may be normal at peak. Comparing the two versions over the same minutes removes that noise.

**Replica ratios are coarse.** 1 new pod and 10 old gives 1 in 11, about 9%. To send exactly 1%, the ingress or mesh must set weights.

A canary does not catch what you do not measure, or slow faults such as a memory leak that appears after hours. Database changes must work with both versions at once.

### Going deeper

**Under-the-Hood Mechanics**

- Analysis needs enough samples; at 1% traffic, rare errors are invisible for a long time.

**AI / Applied AI Production Mapping**

- Model and prompt changes need quality signals (eval scores, user feedback, refusal rate), not only errors and latency. Keep a user on one variant.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  I["① ingress weights"]
  V1["② stable 99%"]
  V2["③ canary 1%"]
  A["④ compare metrics"]
  P["⑤ promote"]
  B["abort: weight 0"]
  I --> V1
  I --> V2
  V1 --> A
  V2 --> A --> P
  A -.-> B
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class I,A ctrl
  class V1,V2,P data
  class B err
```

**Production Config / Debugging**
```yaml
strategy:
  canary:
    steps:
    - setWeight: 1
    - pause: { duration: 10m }
    - analysis: { templates: [{ templateName: error-and-latency }] }
    - setWeight: 20
    - pause: { duration: 15m }
# needs a configured trafficRouting provider for exact weights
```

**Staff-Level Trade-Offs and Pitfalls**

- A canary of a GPU model needs spare GPUs.

## Quiz

1. A vector DB stalls for 40 s and every API pod restarts. Fix the design.
2. A model-server pod exits 137 during startup with a generous GPU. Where do you look?
3. A new prompt passes canary on errors and latency, then users complain. What was missing?

??? success "Answer key (try the quiz first)"

    1. Liveness checks only the process; readiness checks the database; decide on degraded responses. Longer timeouts only move the threshold.
    2. Host memory limit and load-time peak: last state, events, kernel log. More GPU memory does not change a cgroup RAM limit.
    3. A quality signal in the canary analysis. More traffic with the same metrics still cannot see it.

## Hands-on lab

**Goal:** Separate liveness from readiness, produce exit code 137, and gate a canary on metrics.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28 where used; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/health-resources-and-rollouts.py`. Read it before running and predict the output.

```python
--8<-- "health-resources-and-rollouts.py"
```

### 2. Run the experiments

#### Experiment 1

**Liveness depends on the database.** A database blip restarts healthy processes.

```bash
python3 labs/health-resources-and-rollouts.py probes yes
```

```text
liveness checks db=True: in load balancer yyynnnnnnyyy, restarts=6
```

#### Experiment 2

**Readiness only.** Traffic stops, no restarts.

```bash
python3 labs/health-resources-and-rollouts.py probes no
```

```text
liveness checks db=False: in load balancer yyynnnnnnyyy, restarts=0
```

#### Experiment 3

**137.** SIGKILL is signal 9. It does not by itself prove an OOM.

```bash
python3 labs/health-resources-and-rollouts.py oom
```

```text
returncode=-9; a shell or Docker reports 128+9 = 137
```

#### Experiment 4

**1% canary with a bad build.** Few users hurt.

```bash
python3 labs/health-resources-and-rollouts.py canary 0.01 0.05
```

```text
weight=1% requests=100 errors=6 (6.00%, baseline 1%) -> abort; users hurt=6
```

#### Experiment 5

**50% canary, same build.**

```bash
python3 labs/health-resources-and-rollouts.py canary 0.5 0.05
```

```text
weight=50% requests=5000 errors=231 (4.62%, baseline 1%) -> abort; users hurt=231
```

### 3. Change it yourself

- Lower the canary weight to 0.001 and vary the seed. When is the sample too small to judge?
- Add a startup probe for a model that takes 90 seconds to load.
- Compare p99 latency as well as errors.

### 4. Explain it back

1. What is the difference between a memory limit and a CPU limit when exceeded?
2. What does the scheduler look at, requests or limits?
3. How do you prove a 137 was an OOM?

### Try it on real tools (optional)

Needs Docker.

```bash
docker run --name lab-hog --memory=64m --memory-swap=64m python:3.13-slim python -c "x=bytearray(200*1024*1024)"; echo "exit=$?"
docker inspect lab-hog --format 'OOMKilled={{.State.OOMKilled}}'
docker rm lab-hog
docker run --rm --cpus=0.2 python:3.13-slim python -c "import time; t=time.time(); sum(range(10**7)); print(f'wall {time.time()-t:.1f}s cpu {time.process_time():.1f}s')"
```

In the last command, wall time far above CPU time is throttling: the process was paused, not killed.
