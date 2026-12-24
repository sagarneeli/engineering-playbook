# Control Plane Operations

## Zero-downtime cluster upgrades

- **Source:** [How To Upgrade Kubernetes Without Downtime](https://www.youtube.com/shorts/jfRxw5-Gdq8)
- **Source Claims:** Upgrade the control plane first (workloads keep serving; nodes may be older, never newer), then workers one at a time: cordon, drain, upgrade, uncordon. PodDisruptionBudgets keep replicas healthy; managed services surge a new node first.

**Under-the-Hood Mechanics**

- Drain uses the eviction API, which honours PDBs. A PDB that can never be satisfied blocks the drain.
- Upgrade one minor version at a time and check removed APIs first.

**AI / Applied AI Production Mapping**

- Draining a GPU node needs free GPUs elsewhere and minutes to reload weights. Surge a node or set long grace periods for in-flight streams.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  CP["① upgrade control plane"]
  C1["② cordon node"]
  D["③ drain respecting PDB"]
  U["④ upgrade and uncordon"]
  X["PDB or capacity blocks drain"]
  CP --> C1 --> D --> U
  U -->|"next node"| C1
  D -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class CP ctrl
  class C1,D,U data
  class X err
```

**Production Config / Debugging**
```bash
kubectl get pdb -A
kubectl cordon <node>
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data
kubectl uncordon <node>
```

**Staff-Level Trade-Offs and Pitfalls**

- "--delete-emptydir-data" discards local caches, including downloaded weights.

## etcd holds the cluster state

- **Source:** [Role of ETCD in Kubernetes](https://www.youtube.com/shorts/_YvCg5E7xc8)
- **Source Claims:** All cluster state is in etcd. Run 3 or 5 members, snapshot regularly and store snapshots outside the cluster. The Short says backing up etcd backs up the whole cluster; that covers API objects only, not persistent volume or database data ([Kubernetes disaster recovery](../kubernetes-and-reliability/reliability.md)).

**Under-the-Hood Mechanics**

- Raft needs a majority: 3 members tolerate 1 failure, 5 tolerate 2. Writes wait on disk fsync, so slow disks cause leader elections.

**AI / Applied AI Production Mapping**

- Many short-lived jobs and large custom resources from ML platforms can bloat etcd.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  A["① API server write"]
  L["② etcd leader"]
  F["③ majority of followers persist"]
  OK["④ committed"]
  X["majority lost: no writes"]
  A --> L --> F --> OK
  F -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class L ctrl
  class A,F,OK data
  class X err
```

**Production Config / Debugging**
```bash
ETCDCTL_API=3 etcdctl snapshot save /backup/etcd.db   # plus --endpoints and TLS flags
etcdctl endpoint status --write-out=table
```

**Staff-Level Trade-Offs and Pitfalls**

- Test restores; secrets in snapshots need encryption.

## When the API server is down

- **Source:** [Kubernetes if API Server Goes Down!](https://www.youtube.com/shorts/4yp7p7f9FbQ)
- **Source Claims:** Running pods keep serving, because data-plane traffic does not pass through the API server. You lose control: components coordinate only by reading and writing through it.

**Under-the-Hood Mechanics**

- Routing rules stay as last programmed, so endpoint changes are not propagated: a dead pod can keep receiving traffic.
- Kubelets still restart crashed containers locally; rescheduling stops.

**AI / Applied AI Production Mapping**

- Autoscaling stops during the outage, so a traffic spike cannot add GPU replicas.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  API["API server down"]
  DP["① pods keep talking"]
  ST["② no scheduling, scaling or endpoint updates"]
  X["stale endpoints"]
  API -.-> ST -.-> X
  DP --> DP
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class DP data
  class API,ST,X err
```

**Production Config / Debugging**
```bash
kubectl get --raw='/readyz?verbose'    # when reachable
crictl ps                              # on the node, when it is not
```

**Staff-Level Trade-Offs and Pitfalls**

- Do not let application startup depend on calling the API server.

## Quiz

1. A node drain has hung for an hour. Give two causes.
2. Two of three etcd members are lost. What works, and what do you do?
3. The API server is down during a traffic spike. What still works?

??? success "Answer key (try the quiz first)"

    1. An unsatisfiable PDB, or replacements stuck Pending for lack of capacity. Forcing deletion bypasses the protection.
    2. No quorum, so no writes; running pods continue. Recover members or restore from snapshot per the etcd procedure.
    3. Existing pods and routing; no scaling or new scheduling. Shed load at the gateway.
