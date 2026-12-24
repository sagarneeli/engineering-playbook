# Health, Resources and Rollouts

## Liveness vs readiness

- **Source:** [Kubernetes Liveness vs Readiness Probes, Done Right!](https://www.youtube.com/shorts/oM5-knpFPw4)
- **Source Claims:** A liveness handler that queries the database turns a slow database into a restart cascade across all pods. Liveness should only answer "is the process able to reply"; readiness checks dependencies and removes the pod from traffic without killing it.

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
