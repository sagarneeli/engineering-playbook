# Isolation and Runtime

## Agent isolation, from shared-kernel containers to microVM sandboxes

- **Source:** [Why Docker Made Such Big Changes?](https://www.youtube.com/shorts/PQhAAZO6D4M)
- **Source Claims:** A coding agent in a container read a host secrets file via the mounted Docker socket. Containers share the host kernel. Docker Sandboxes puts the agent in a microVM with its own kernel and Docker engine. API keys stay on the host. A host-side proxy injects them into outbound requests and blocks non-allowlisted destinations.

**Under-the-Hood Mechanics**

- A container is namespaces (pid, mnt, net, user) plus cgroups plus seccomp and LSM filters. It is not a security boundary against the kernel: every syscall hits the *host* kernel's attack surface.
- `/var/run/docker.sock` is effectively root on the host. Whoever can talk to dockerd can run `docker run -v /:/host`. Mounting it means the "isolation" is advisory.
- A microVM (Firecracker / Cloud Hypervisor / Apple Virtualization style) moves the boundary to the hypervisor. Guest syscalls hit the *guest* kernel. Escape needs a hypervisor or VMM bug, a much smaller surface than the full Linux syscall API.
- Costs: boot time (tens to hundreds of ms with snapshots), memory overhead per VM (guest kernel plus page cache, duplicated), no cross-VM page sharing, and virtio I/O overhead on disk and net.
- **Credential injection pattern:** the secret never enters the trust zone. Egress goes through a host-side forward proxy that (a) allowlists by domain, (b) adds the `Authorization` header. Compromised agent code can *use* the key through the proxy but cannot *exfiltrate* it, which limits the damage to the allowlisted endpoints.

**AI / Applied AI Production Mapping**

- Any system that executes model-generated code (code interpreters, agentic CI, eval harnesses, RAG tools running user-supplied parsers) is a multi-tenant arbitrary-code-execution problem. Treat the LLM as untrusted input to a shell.
- Kubernetes mapping: `RuntimeClass` selecting Kata Containers or gVisor for agent pods, `NetworkPolicy` default-deny egress plus an egress gateway doing key injection, and no `hostPath` or socket mounts.
- Prompt injection raises the stakes. A tool-using agent reading a hostile web page can be steered into running attacker commands, so the sandbox is your last line of defense.
- GPU wrinkle: passing a GPU into a microVM needs VFIO/passthrough or vGPU/MIG. That is the main reason many teams keep GPU inference in plain containers and sandbox only the *tool execution* tier on CPU.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  subgraph HOST["Host: trusted"]
    direction TB
    KEYS["Secret store: API keys"]
    PROXY["Egress proxy: allowlist plus key injection"]
    HV["Hypervisor / VMM"]
  end
  subgraph VM["microVM: untrusted"]
    direction TB
    GK["Guest kernel"]
    AGENT["Agent process"]
    CTR["Containers created by agent"]
  end
  EXT["LLM API / allowed domains"]
  BAD["Non-allowlisted site"]
  AGENT -->|"① needs to build and test, asks guest dockerd"| CTR
  CTR -->|"② syscalls hit GUEST kernel, not host"| GK
  GK -->|"③ virtio net frames exit VM"| HV
  HV -->|"④ all egress forced via proxy"| PROXY
  KEYS -->|"⑤ key added here, never in VM"| PROXY
  PROXY -->|"⑥ allowed: forward with auth header"| EXT
  PROXY -.->|"⑦ denied: drop and log"| BAD
  AGENT -.->|"escape attempt: kernel bug stops at guest"| GK
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class KEYS,PROXY,HV ctrl
  class AGENT,CTR,GK,EXT data
  class BAD err
```

**Production Config / Debugging**
```yaml
# Kata-backed sandbox for agent tool execution (assumes Kata installed and RuntimeClass registered)
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata: { name: kata }
handler: kata

apiVersion: v1
kind: Pod
metadata: { name: agent-tool-runner }
spec:
  runtimeClassName: kata            # guest kernel boundary
  automountServiceAccountToken: false
  containers:
  - name: runner
    image: registry.example.com/agent-runner:1.4
    securityContext: { runAsNonRoot: true, readOnlyRootFilesystem: true, allowPrivilegeEscalation: false, capabilities: { drop: ["ALL"] } }
    env:
    - { name: HTTPS_PROXY, value: "http://egress-gw.sandbox.svc:3128" }   # key injection lives in the gateway
    resources: { limits: { cpu: "2", memory: 4Gi } }
```
```bash
# Audit: any pod mounting the docker socket or hostPath is an escape path
kubectl get pods -A -o json | jq -r '.items[] | select(.spec.volumes[]?.hostPath.path | tostring | test("docker.sock|^/$")) | .metadata.namespace+"/"+.metadata.name'
# Confirm the pod really runs under the guest kernel (kernel version differs from node)
kubectl exec agent-tool-runner -- uname -r ; kubectl get node <n> -o jsonpath='{.status.nodeInfo.kernelVersion}'
```

**Staff-Level Trade-Offs and Pitfalls**

- Latency vs. blast radius: microVM cold start hurts interactive agents. Mitigate with pre-warmed pools and snapshot restore.
- gVisor vs. Kata: gVisor cuts the syscall surface without a full VM but has compatibility and performance gaps (I/O-heavy, some ioctls). Kata gives a real kernel but costs memory.
- The proxy is now a high-value, high-availability dependency and a TLS-interception decision (CONNECT tunnelling with SNI allowlists avoids MITM but can't inject headers).
- Allowed-domain exfiltration remains: an agent can POST data to the allowlisted LLM endpoint. The proxy limits where, not what.
- Don't confuse "key not in VM" with "key not misusable": add per-sandbox scoped keys, spend caps and rate limits.

## Agent Substrate: decoupling agent sessions from pods

- **Source:** [What is Agent Substrate?](https://www.youtube.com/shorts/cEMsSZvNmiE)
- **Source Claims:** Agents spend roughly 90–95% of a session waiting (model calls, human approval), so one pod per agent wastes capacity. Deleting the pod loses in-memory state and a cold restart can take 20+ s. Substrate runs on Kubernetes with a smaller pool of long-lived worker pods, each hosting multiple gVisor-sandboxed "actors" (sessions). Idle actors are checkpointed (memory and files) to storage. A router holds the incoming message, a controller picks a worker, state is restored and the agent resumes in under 500 ms. Claimed: ~10× more agents per hardware, ~250 sessions on 8 pods.

**Under-the-Hood Mechanics** *(elaboration; the Short does not give implementation details)*

- Kubernetes schedules *pods*; Substrate adds a second scheduling layer for *actors* inside pods, so the kube scheduler, kubelet and CRI see only the workers. This sidesteps pod-churn limits (API server writes, scheduler throughput, image pulls, ~per-node pod caps).
- Suspend/resume is checkpoint/restore of process memory plus filesystem delta. gVisor's user-space kernel (the Sentry) owns the guest's kernel state, which makes snapshotting practical. Restore time is bounded by snapshot size and storage bandwidth, so small working sets resume fast and multi-GB ones do not.
- Wake path is request-driven: the router buffers inbound events while the actor is dormant (so webhooks and approvals aren't lost), then the controller places the actor by capacity and locality.
- Failure modes: restore on a worker with different CPU features, snapshot corruption, router buffer overflow, thundering herd when many actors wake together, and noisy neighbours inside one pod (shared memory cgroup).

**AI / Applied AI Production Mapping**

- Same economics as serverless for agentic workloads: long wait on LLM and human, short bursts of CPU. Cost scales with *active* sessions, not total sessions.
- Agent harnesses with tool sandboxes (code execution, browser, shell) are the target. GPU inference stays separate (vLLM/Triton pools). Substrate-style systems host the *tool-execution* tier.
- Resume latency adds directly to user-visible turn latency, so budget it next to TTFT. Under 500 ms is fine behind a human approval, not fine inside a tight tool loop.
- Isolation changes: many tenants per pod means the sandbox (gVisor) is your boundary, not the pod. Keep one tenant's sessions off another's worker if compliance requires it.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant H as Human approval
  participant R as Substrate router
  participant K as Controller
  participant W as Worker pod with gVisor sandboxes
  participant S as Snapshot storage
  Note over W: actor A idle, waiting on human
  W->>S: ① checkpoint memory plus files, free the slot
  H->>R: ② approval event for actor A
  R->>R: ③ hold message, actor dormant
  R->>K: ④ wake request
  K->>W: ⑤ pick worker with free capacity
  S-->>W: ⑥ restore snapshot into new sandbox
  W-->>R: ⑦ ready, under 500 ms claimed
  R->>W: ⑧ deliver held message, agent continues
  Note over K,W: failure path: restore fails, retry on another worker, else cold start 20+ s
```
(Excalidraw color key: ③ buffering amber, ⑥ restore green data path, failure note red.)

**Production Config / Debugging**
```bash
# Vanilla-Kubernetes equivalents you can run today to measure the problem Substrate solves
kubectl top pods -n agents --sort-by=memory | head           # idle agent pods still holding memory
kubectl get pods -n agents -o json | jq '[.items[] | .spec.containers[].resources.requests.memory] | length'   # pod count vs. active sessions
# Per-sandbox runtime on gVisor nodes (RuntimeClass gvisor / runsc)
runsc --root /run/containerd/runsc/k8s.io list
```

**Staff-Level Trade-Offs and Pitfalls**

- Density vs. blast radius: more tenants per pod means a worker-level bug or OOM kills many sessions at once. Set per-actor memory limits and spread tenants across workers.
- Checkpointing cost: write-heavy agents (large repos, browsers) produce big snapshots. Cap session state or snapshot incrementally.
- Lost non-idempotent work: restoring a checkpoint taken before a side effect can repeat it (a second PR comment or payment call). Journal tool calls with idempotency keys.
- You are now running a scheduler. Operational complexity and a new SPOF (router/controller) replace simple pod-per-agent. Worth it only at large session counts.

## Quiz

1. Your code-interpreter service runs LLM-generated Python in ordinary containers on shared GPU nodes. A pentest shows a user can read other tenants' files via a mounted `docker.sock` used for "image builds". Rank your remediation options and justify the top pick: (A) seccomp profile, (B) Kata/gVisor RuntimeClass for the interpreter tier, (C) rootless buildkit with no socket, (D) per-tenant namespace plus NetworkPolicy.
2. Sandbox p99 cold start is 1.8 s and kills interactive agent UX. What do you change without weakening isolation, and what risk does your fix introduce?
3. An agent in a microVM with proxy-injected keys exfiltrates private customer data. Keys were never exposed. How, and which control closes it?
4. You run 20k concurrent coding-agent sessions as one pod each. Utilisation is 6%, kube-apiserver and scheduler are saturated at every morning ramp-up, and cold start is 25 s. Compare (A) bigger nodes plus HPA, (B) scale-to-zero idle pods with persistent volumes, (C) a worker-pool / checkpoint-restore substrate. What breaks with each?

??? success "Answer key (try the quiz first)"

    1. **Best: (C) first, then (B).** Root cause is the socket (root-equivalent control plane), not syscall filtering. Removing it (rootless buildkit or a remote builder) closes the cross-tenant read. (B) then provides defense in depth for model-generated code, which is the true threat. (A) is a filter on the same shared kernel. (D) doesn't stop a socket holder from creating host-mounted containers and runner-up (D) breaks the moment the socket exists.
    2. Use pre-warmed microVM pools and memory snapshot restore, keeping per-run fresh state (restore from a clean snapshot, never reuse a used VM). Risk: snapshot reuse duplicates RNG/entropy and cached secrets, and a pool that reuses a dirty VM across tenants reintroduces cross-tenant leakage. Weakening isolation (falling back to plain containers) is the wrong trade.
    3. Exfiltration through *permitted* channels: data sent in a prompt or POST body to an allowlisted LLM or SaaS endpoint, or via DNS if DNS egress isn't controlled. Close with destination-level data controls (egress content inspection where feasible, DNS filtering, scoped credentials, least-privilege data access for the agent). Key hiding alone only prevents key theft.

    4. **(C) first.** (A) treats symptoms: 94% idle capacity just gets bigger, and the API server and scheduler limits remain. (B) saves money but resume means a cold pod start (25 s) and loses in-memory state, so it fails the UX. (C) hosts many sandboxed sessions per pod and resumes from checkpoint (claimed under 500 ms) while Kubernetes sees only the worker pool. Caveats: snapshot size limits, side-effect idempotency, per-worker blast radius, and you now operate a second scheduler. Phase it in for the idle-heavy long sessions first.

## Hands-on lab

**Goal:** Limit what untrusted code can reach, and suspend and resume an agent session.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28 where used; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/isolation-and-runtime.py`. Read it before running and predict the output.

```python
--8<-- "isolation-and-runtime.py"
```

### 2. Run the experiments

#### Experiment 1

**Shared environment.** Generated code reads the key.

```bash
python3 labs/isolation-and-runtime.py env shared
```

```text
shared -> secret visible: demo-not-a-real-key
```

#### Experiment 2

**Scrubbed environment.** This is not a sandbox: the code can still read your files and use the network.

```bash
python3 labs/isolation-and-runtime.py env clean
```

```text
clean -> secret visible: None
```

#### Experiment 3

**CPU limit.** A runaway loop is killed.

```bash
python3 labs/isolation-and-runtime.py limit
```

```text
runaway loop ended by signal 24
```

#### Experiment 4

**Suspend and resume.** Only explicit state survives this toy version; real snapshots also keep memory.

```bash
python3 labs/isolation-and-runtime.py session
```

```text
resumed: ['read ticket', 'drafted fix', 'approved, applied']
```

### 3. Change it yourself

- From the "clean" child, try reading a file in your home directory. Note that it works.
- Make the resume fail (corrupt the file) and add a cold-start fallback.
- Do the Docker version below and check which of these it closes.

### 4. Explain it back

1. What does a container share with the host that a microVM does not?
2. Why inject credentials at a proxy and not in the sandbox?
3. What must a snapshot never contain?

### Try it on real tools (optional)

Needs Docker. No network, read-only, limited:

```bash
docker run --rm --network none --read-only --cap-drop ALL --memory 128m --pids-limit 50 --user 65534 python:3.13-slim python -c "
import socket
try: socket.create_connection(('1.1.1.1', 443), 2)
except OSError as e: print('network:', e)
try: open('/x', 'w')
except OSError as e: print('write:', e)
"
```
