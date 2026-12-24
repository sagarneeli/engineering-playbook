# Control Plane Operations

## Before you start

New to Kubernetes? Read [Kubernetes from zero](../foundations/kubernetes.md) first. The short version: a **cluster** is a group of machines. Some run the **control plane** (the decision makers). The rest are **worker nodes**, which run your apps inside **pods**.

### Why upgrades are tricky

Kubernetes releases new versions a few times a year, and old ones stop getting security fixes. Upgrading a node means restarting its software, sometimes the whole machine. Pods on that node die when it does. "Zero downtime" means users never notice.

So before touching a node you must move its pods somewhere else, without ever having too few copies running.

### The terms, in the order you use them

**Node.** One machine in the cluster. Think of three: A, B and C.

**Cordon.** Marking a node "no new pods here". Pods already on it keep running. It is like closing a restaurant section to new guests while seated ones finish.

**Evict.** Asking a pod to stop, politely, so it can be recreated on another node. The pod is not moved; a new one is created elsewhere and the old one is removed.

**Drain.** Cordon the node, then evict every pod on it, one after another, until it is empty. (DaemonSet pods, which run on every node, are left alone.)

**Upgrade.** With the node empty, update its kubelet and other software, or replace the machine.

**Uncordon.** Remove the mark. The node accepts pods again.

**PodDisruptionBudget (PDB).** A rule you write that limits how many pods of an app may be taken down *on purpose* at once, for example "at least 2 web pods must stay available". Drain asks permission for every eviction, and the budget says yes or "not yet". It does not protect against crashes or a machine losing power.

### Watch one upgrade

Your app wants 3 pods, one per node, with a budget of "at least 2 available".

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant You
  participant K as Kubernetes
  participant A as Node A
  participant B as Node B
  You->>K: ① cordon A
  Note over A: no new pods
  You->>K: ② drain A
  K->>K: ③ budget: 3 healthy, 2 required, so 1 may go
  K->>A: ④ evict the web pod
  K->>B: ⑤ create a replacement
  Note over B: replacement becomes ready
  You->>A: ⑥ upgrade the now empty node
  You->>K: ⑦ uncordon A
  Note over You,B: repeat for B, then C
```

While the replacement starts, only 2 pods are healthy, so the budget allows no further eviction. That pause is what keeps the app up.

The commands look like this (read them now; the lab below lets you try a cluster):

```bash
kubectl cordon node-a
kubectl drain node-a --ignore-daemonsets --delete-emptydir-data   # the second flag discards pods' temporary files
# upgrade the machine
kubectl uncordon node-a
```

```bash
# the budget, created once per app
kubectl create pdb web-pdb --selector=app=web --min-available=2
```

### Where the control plane fits

The control plane is upgraded **first**, because newer control planes can talk to slightly older nodes but not the reverse. A **managed service** (such as EKS, GKE or AKS) is a cloud provider running the control plane for you. Some add a fresh node before draining an old one, called a **surge**, so there is spare room.

### Other words on this page

**etcd** is the cluster's database. A **snapshot** is a copy of it at one moment. **Quorum** means a majority of etcd copies agreeing, so 2 of 3. The **API server** is the front door all components and \`kubectl\` talk through.


## Zero-downtime cluster upgrades

- **Source:** [How To Upgrade Kubernetes Without Downtime](https://www.youtube.com/shorts/jfRxw5-Gdq8)
- **Source Claims:** Upgrade the control plane first (workloads keep serving; nodes may be older, never newer), then workers one at a time: cordon, drain, upgrade, uncordon. PodDisruptionBudgets keep replicas healthy; managed services surge a new node first.

### Start here

Upgrading means restarting the machines your applications run on. The goal is to move them out of the way first, one machine at a time.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  C["① upgrade control plane"] --> K["② cordon a node: no new pods"]
  K --> D["③ drain: evict pods, respecting budgets"]
  D --> U["④ upgrade and reboot the node"]
  U --> A["⑤ uncordon"]
  A -->|"next node"| K
```

**Version rule.** The API server goes first because kubelets may lag behind it, but must not be ahead. Go one minor version at a time.

| Budget with 3 replicas | Drain behaviour |
|---|---|
| minAvailable 2 | One pod moves at a time |
| minAvailable 3 | Nothing can move, upgrade stalls |

Before starting, check for removed API versions in your manifests, spare capacity for the evicted pods, and that each app has more than one replica.

### Going deeper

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

### Start here

Everything Kubernetes knows (deployments, secrets, node records) is stored in **etcd**. It stays correct with several copies by requiring a **majority** to agree on each write.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant A as API server
  participant L as etcd leader
  participant F1 as follower 1
  participant F2 as follower 2
  A->>L: ① write
  L->>F1: ② replicate
  L->>F2: ② replicate
  F1-->>L: ③ stored
  L-->>A: ④ committed, 2 of 3 is a majority
```

| Members | Majority | Can lose |
|---|---|---|
| 1 | 1 | 0 |
| 3 | 2 | 1 |
| 4 | 3 | 1 |
| 5 | 3 | 2 |

Odd numbers give the best tolerance for the cost. A snapshot holds the objects, including the *claim* for a disk, but not what is written on the disk.

### Going deeper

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

### Start here

It helps to split the cluster in two. The **control plane** decides. The **data plane** (kubelets, container runtime, network rules) carries out what was last decided.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  API["API server down"] -.->|"no new decisions"| N["nodes"]
  U["users"] -->|"① traffic still flows"| R["existing network rules"] --> P["running pods"]
```

| Still works | Stops |
|---|---|
| Running containers | Deploys and kubectl |
| Existing routing | Scheduling and autoscaling |
| Container restarts by the local kubelet | Replacing pods from a dead node |
| Cached DNS | Updating endpoints |

So an outage here is quiet at first and grows worse as reality drifts: a pod dies but traffic may still be sent to it. Controllers and operators that need the API stop working too.

### Going deeper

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

## Hands-on lab

**Goal:** Write a tiny control loop, take the API server away, lose etcd quorum, and drain nodes under a disruption budget.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28, kind 0.33; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/control-plane-operations.py`. Read it before running and predict the output.

```python
--8<-- "control-plane-operations.py"
```

### 2. Run the experiments

#### Experiment 1

**API server down.** Running pods keep running; a dead one is not replaced until it returns.

```bash
python3 labs/control-plane-operations.py outage
```

```text
ok          api_up=True  running=['p1', 'p2', 'p3']
api down    api_up=False running=['p1', 'p2', 'p3']
pod dies    api_up=False running=['p1', 'p3']
still down  api_up=False running=['p1', 'p3']
api back    api_up=True  running=['p1', 'p3', 'p4']
```

#### Experiment 2

**Three members, one lost.**

```bash
python3 labs/control-plane-operations.py quorum 3 1
```

```text
3 members, 1 failed: need 2, have 2 -> writes OK
```

#### Experiment 3

**Four members, two lost.** The fourth bought nothing.

```bash
python3 labs/control-plane-operations.py quorum 4 2
```

```text
4 members, 2 failed: need 3, have 2 -> NO WRITES
```

#### Experiment 4

**Drain with a budget that leaves room.**

```bash
python3 labs/control-plane-operations.py drain 6 3 4
```

```text
n0: evict 2, ok
n1: evict 2, ok
n2: evict 2, ok
```

#### Experiment 5

**Budget equal to replica count.** The upgrade cannot finish.

```bash
python3 labs/control-plane-operations.py drain 3 3 3
```

```text
n0: evict 0 of 1, then wait for replacements (BLOCKED forever)
n1: evict 0 of 1, then wait for replacements (BLOCKED forever)
n2: evict 0 of 1, then wait for replacements (BLOCKED forever)
```

### 3. Change it yourself

- Add endpoint updates to `outage`: traffic keeps going to the dead pod. Show the error rate.
- Compute how many failures 5 and 7 members tolerate.
- Make `drain` reschedule evicted pods onto other nodes with a capacity limit.

### 4. Explain it back

1. Why are odd member counts used?
2. What does an etcd snapshot not contain?
3. What keeps serving traffic during a control plane outage, and what goes stale?

### Try it on real tools (optional)

Needs Docker, `kubectl` and kind (`brew install kind`). Uses about 2 GB of RAM.

```bash
kind create cluster --name lab --wait 120s
kubectl create deploy web --image=nginx --replicas=3
kubectl rollout status deploy/web
kubectl -n kube-system exec etcd-lab-control-plane -- etcdctl --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key get /registry/deployments/default/web --keys-only
docker exec lab-control-plane mv /etc/kubernetes/manifests/kube-apiserver.yaml /tmp/   # API server stops
sleep 30; kubectl get pods --request-timeout=5s                                        # fails: no API
docker exec lab-control-plane crictl ps | grep nginx                                  # pods still run
docker exec lab-control-plane mv /tmp/kube-apiserver.yaml /etc/kubernetes/manifests/
sleep 40; kubectl get pods                                                            # API is back
kind delete cluster --name lab
```
