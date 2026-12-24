# Kubernetes Internals

## The pause container holds the pod sandbox

- **Source:** [What Is the Pause Container in Kubernetes?](https://www.youtube.com/shorts/NXrrVb_tMaQ)
- **Source Claims:** A hidden container starts first and stops last, holding the pod's network namespace. App containers join it and can restart without changing the pod IP. If it dies, the kubelet rebuilds the sandbox and the pod can get a new IP.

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
