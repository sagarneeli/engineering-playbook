# Kubernetes Internals

## Before you start

Basics: [Kubernetes from zero](../foundations/kubernetes.md) and [containers](../foundations/containers.md).

A **pod** is one or more containers that are scheduled together and share a network. "Share a network" is literal: they see the same IP address and can reach each other through `localhost`, the machine's name for itself.

The kernel creates this sharing with a **network namespace**: a private set of network interfaces, addresses and ports. Something has to keep that namespace in existence even when your app container crashes. That job belongs to the **pause container**, a tiny process that only waits.

| Term | Plain meaning |
|---|---|
| Container runtime | The software on a node that actually starts containers, such as containerd |
| Sandbox | Here, the pod's shared environment, held open by the pause container |
| Sidecar | A helper container beside your app, for logs or proxying |

**Order of events:** the kubelet asks the runtime to create the sandbox, the pod gets its IP, then your containers start and join it.


## The pause container holds the pod sandbox

- **Source:** [What Is the Pause Container in Kubernetes?](https://www.youtube.com/shorts/NXrrVb_tMaQ)
- **Source Claims:** A hidden container starts first and stops last, holding the pod's network namespace. App containers join it and can restart without changing the pod IP. If it dies, the kubelet rebuilds the sandbox and the pod can get a new IP.

### Start here

Containers in one pod can talk over `localhost` and share an IP. But containers crash and restart. If the IP belonged to the app container, it would change each time.

So something else owns it: a tiny container that does nothing but sleep.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  subgraph POD["Pod, one IP"]
    direction LR
    PA["pause: holds the network namespace"]
    APP["app container"] -->|"joins"| PA
    SC["sidecar container"] -->|"joins"| PA
  end
```

| Event | Pod IP |
|---|---|
| App container restarts | Unchanged |
| Sidecar restarts | Unchanged |
| Pause container dies | Sandbox rebuilt, may change |
| Pod deleted and recreated | New |

It starts first so the network exists before your code runs, and you can see it on a node with the container runtime tools, though not with `kubectl get pods`. Ports are shared too: two containers in one pod cannot both listen on 8080.

### Going deeper

**Under-the-Hood Mechanics**

- CRI RunPodSandbox creates the namespaces, CNI assigns the IP, then containers join. The pause process also reaps zombies when the PID namespace is shared.
- Pulling the pause image must work, or no pod on the node can start.

**AI / Applied AI Production Mapping**

- Model-server pods with sidecars (proxy, weight fetcher) share localhost and ports through this sandbox. Stuck "ContainerCreating" on GPU nodes is often sandbox or CNI, such as IP exhaustion, not the model.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant K as kubelet
  participant R as container runtime
  participant N as CNI plugin
  K->>R: ① RunPodSandbox
  R->>N: ② set up network namespace
  N-->>R: ③ pod IP
  R->>R: ④ start pause
  K->>R: ⑤ create and start app containers
  Note over K,R: failure path: pause dies, sandbox is recreated, IP may change
```

**Production Config / Debugging**
```bash
crictl pods
crictl inspectp <pod-id> | jq '.status.network.ip'
kubectl get events --field-selector reason=FailedCreatePodSandBox
```

**Staff-Level Trade-Offs and Pitfalls**

- Never cache pod IPs; discover through Services.

## Quiz

1. New GPU pods sit in ContainerCreating on one node only. What do you check?
2. A peer list built from pod IPs breaks after a node hiccup. Why, and what replaces it?
3. An air-gapped cluster cannot start any pod on a new node. Name a likely cause.

??? success "Answer key (try the quiz first)"

    1. Sandbox events, CNI logs, pod IP exhaustion and the pause image pull.
    2. Recreated sandboxes get new IPs. Use a headless Service or StatefulSet DNS names.
    3. The pause image is not mirrored or configured for the runtime.

## Hands-on lab

**Goal:** See that containers in a pod share a network namespace held by another process.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28 where used; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/kubernetes-internals.py`. Read it before running and predict the output.

```python
--8<-- "kubernetes-internals.py"
```

### 2. Run the experiments

#### Experiment 1

**With a pause container.** The namespace outlives the app.

```bash
python3 labs/kubernetes-internals.py pause
```

```text
app starts, pod IP 10.0.0.7
app crashes and restarts, pod IP 10.0.0.7
```

#### Experiment 2

**Without one (model).** A restart would take the namespace with it.

```bash
python3 labs/kubernetes-internals.py nopause
```

```text
app starts, pod IP 10.0.0.7
app crashes and restarts, pod IP 10.0.0.8 <- peers now point at nothing
```

### 3. Change it yourself

This model is deliberately small. The real learning is in the Docker version below.

### 4. Explain it back

1. Which namespaces do containers in a pod share by default?
2. Why is `localhost` enough between a sidecar and an app?
3. What happens to the pod if the sandbox itself dies?

### Try it on real tools (optional)

Needs Docker. Build a two-container "pod" by hand:

```bash
docker run -d --name lab-sandbox redis:7-alpine sleep 600
docker run -d --name lab-web --network container:lab-sandbox nginxinc/nginx-unprivileged:stable-alpine-slim
sleep 2
docker run --rm --network container:lab-sandbox redis:7-alpine sh -c "wget -qO- 127.0.0.1:8080 | head -4; ip -4 addr show eth0"
docker restart lab-web
docker run --rm --network container:lab-sandbox redis:7-alpine ip -4 addr show eth0    # same IP
docker rm -fv lab-web lab-sandbox
```
