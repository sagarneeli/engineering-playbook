# Isolation and Runtime

## Before you start

Basics: [containers](../foundations/containers.md) and [language models](../foundations/language-models.md).

An **agent** asks a model what to do, then runs the commands it answers with. This page is about the box those commands run in.

| Term | Plain meaning |
|---|---|
| Host | The real machine |
| Guest | The system running inside a virtual machine |
| Sandbox | A restricted place to run code you do not trust |
| Docker daemon and socket | The background program that creates containers, and the file used to send it orders |
| Hypervisor | Software that creates and runs virtual machines |
| microVM | A stripped-down virtual machine that starts very fast |
| gVisor | A sandbox that intercepts a program's system calls before the host kernel sees them |
| Egress proxy | A go-between that all outgoing traffic must pass through |
| Allowlist | The only destinations permitted |
| Pod | Kubernetes' unit for running containers |
| Checkpoint and restore | Save a running session to storage, and bring it back later |
| Cold start | The wait while something starts from nothing |

**How it fits:** the first concept is about *containing* one agent. The second is about running *thousands* cheaply while each still has its box.


## Agent isolation, from shared-kernel containers to microVM sandboxes

- **Source:** [Why Docker Made Such Big Changes?](https://www.youtube.com/shorts/PQhAAZO6D4M)
- **Source Claims:** A coding agent in a container read a host secrets file via the mounted Docker socket. Containers share the host kernel. Docker Sandboxes puts the agent in a microVM with its own kernel and Docker engine. API keys stay on the host. A host-side proxy injects them into outbound requests and blocks non-allowlisted destinations.

### Start here: what problem is this?

A coding agent is a program that asks a model what to do next and then **runs the answer**: shell commands, package installs, tests. You did not write those commands and you cannot review each one. So the question is not "will the agent behave?" but "what can it reach when it does not?"

Three things can make it misbehave:

| Cause | Example |
|---|---|
| Model mistake | Deletes the wrong directory while "cleaning up" |
| Prompt injection | A README or web page tells the agent to upload your credentials |
| Malicious dependency | An install script runs during a package install |

### What a container actually isolates

A container is an ordinary process with restrictions applied by the **host's** kernel.

| Mechanism | What it limits | What it does not do |
|---|---|---|
| Namespaces | What the process can *see*: other processes, mounts, network | Give it a separate kernel |
| cgroups | How much CPU, memory and how many processes it can *use* | Limit what it can read |
| Capabilities | Which root powers it holds | Protect files you mounted into it |
| seccomp | Which system calls it may make | Fix bugs in the calls still allowed |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  subgraph C["Containers: one shared kernel"]
    direction TB
    A1["Agent container"]
    A2["Your database container"]
    K1["Host kernel"]
    A1 --> K1
    A2 --> K1
  end
  subgraph V["microVM: a kernel of its own"]
    direction TB
    A3["Agent process"]
    G["Guest kernel"]
    H["Hypervisor"]
    K2["Host kernel"]
    A3 --> G --> H --> K2
  end
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class A1,A3 err
  class A2 data
  class K1,K2,G,H ctrl
```

With containers, one kernel bug reachable by an allowed system call affects everything on the machine. With a microVM, the attacker has to get through the guest kernel **and** the hypervisor.

### The escape, step by step

The video's story is an agent in a container reading a secrets file on the host. No kernel bug was needed, only the Docker socket.

The Docker CLI does not create containers itself. It sends requests to a background service, the **Docker daemon**, which has root on the host. The socket file `/var/run/docker.sock` is how requests reach it. Agents often get this socket mounted so they can build and test images.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant A as Agent in a container
  participant S as docker.sock
  participant D as Docker daemon, root on host
  participant N as New container
  participant F as Host secrets file
  Note over A,F: the agent cannot see the file from its own container
  A->>S: ① create a container and mount the host folder
  S->>D: ② request arrives, no check on who is asking
  D->>N: ③ daemon creates it, because that is its job
  N->>F: ④ reads the file through the mount
  N-->>A: ⑤ contents returned to the agent
```

Nothing was "broken into". Every step is the system working as designed, which is why scanning for vulnerabilities does not find it.

### The redesign: move the boundary, keep the key outside

Two separate ideas do two separate jobs. Do not mix them up.

| Idea | Stops | Does not stop |
|---|---|---|
| microVM with its own Docker engine | Reaching host files and host containers | Misusing whatever network access it has |
| Host-side proxy that adds API keys | Stealing the key | Using the key through the proxy |
| Proxy allowlist | Sending data to unknown sites | Sending data to an allowed site |

Follow one API call. The agent sends a request **without** a key. The proxy checks the destination. If it is allowed, the proxy adds the `Authorization` header and forwards it. The response comes back to the agent. A full dump of the sandbox's memory and disk would not contain the key.

### Choosing a level of isolation

| Option | Boundary | Start-up | Fits |
|---|---|---|---|
| Hardened container | Host kernel plus filters | Fastest | Code you wrote and reviewed |
| gVisor | A user-space kernel answers most system calls | Fast | Untrusted code, modest I/O |
| microVM (Firecracker, Kata) | Hardware virtualisation | Slower, needs a guest kernel | Untrusted code that needs full Linux |
| Separate machine | Physical | Slowest | Highest-risk or regulated tenants |

### Going deeper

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

### Start here: why one pod per agent is wasteful

Picture one session, minute by minute:

| Phase | Time | CPU needed | Memory held |
|---|---|---|---|
| Read the ticket, run a search | 5 s | Yes | Yes |
| Wait for the model | 20 s | No | Yes |
| Run tests | 30 s | Yes | Yes |
| Wait for a person to approve | 10 min | No | Yes |

The pod holds its memory reservation the whole time. The video puts the waiting share at about 90 to 95%.

The two obvious fixes both fail:

- **Keep the pod running:** you pay for idle capacity.
- **Delete the pod and recreate it later:** the in-memory state is gone, and the video puts a cold start at 20 seconds or more.

The way out is a third option: **save the session, free the slot, restore it when something happens.**

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  subgraph B["One pod per session"]
    direction TB
    P1["Pod: session 1, waiting"]
    P2["Pod: session 2, waiting"]
    P3["Pod: session 3, working"]
    P4["Pod: session 4, waiting"]
  end
  subgraph S["Shared workers"]
    direction TB
    W["Worker pod: only active sessions occupy it"]
    ST["Storage: sleeping sessions as snapshots"]
    W -->|"① session goes idle: save"| ST
    ST -->|"② event arrives: restore"| W
  end
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class P1,P2,P4 err
  class P3,W data
  class ST ctrl
```

### The life of one session

```mermaid
%%{init: {'look': 'handDrawn'}}%%
stateDiagram-v2
  [*] --> Running
  Running --> Suspending : ① waiting on model or human
  Suspending --> Asleep : ② memory and files saved
  Asleep --> Restoring : ③ message arrives and is held
  Restoring --> Running : ④ state restored, message delivered
  Restoring --> ColdStart : restore fails
  ColdStart --> Running : slower, in-memory state lost
```

### A worked capacity estimate

These are illustrative numbers, not measurements. Say you have 1,000 open sessions, each needs 1 GiB, and each is active 8% of the time.

| Design | Sessions in memory | Memory needed |
|---|---|---|
| One pod per session | 1,000 | 1,000 GiB |
| Suspend when idle, average | about 80 | about 80 GiB |
| Suspend when idle, with room for 3x bursts | about 240 | about 240 GiB |

The saving depends on the burst headroom you keep. If every session wakes at once, after an outage or a batch of approvals, you need a queue. Snapshot storage and restore bandwidth are the new costs.

### Going deeper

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
