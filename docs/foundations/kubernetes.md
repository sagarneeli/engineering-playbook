# Kubernetes from zero

## The problem

One container on one machine is easy. Fifty containers on ten machines raises questions: which machine runs what, what happens when a machine dies, and how do they find each other? **Kubernetes** (often written K8s) is a system that answers them.

## The one idea

You do not tell it *what to do*. You describe *what you want* ("3 copies of my web app") and it keeps making reality match. A program that does this comparing and fixing is a **controller**, and the repeated loop is called **reconciliation**.

## The pieces

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  Y["you, using kubectl"] -->|"desired state"| API["API server"]
  subgraph CP["Control plane: decides"]
    direction LR
    API <--> E["etcd: database of the cluster"]
    API <--> S["scheduler: picks a machine"]
    API <--> C["controllers: fix differences"]
  end
  subgraph N["Nodes: do the work"]
    direction LR
    KL["kubelet: agent on each node"] --> P["pods running your containers"]
  end
  API <--> KL
```

| Term | Plain meaning |
|---|---|
| Cluster | All the machines managed together |
| Node | One machine, physical or virtual |
| Control plane | The components that make decisions |
| API server | The single front door; everything reads and writes through it |
| etcd | The database holding everything the cluster knows |
| Scheduler | Chooses a node for each new pod |
| kubelet | The agent on a node that starts and watches containers |
| kubectl | The command line tool you use to talk to the API server |

## The objects you create

| Object | What it is for |
|---|---|
| Pod | The smallest unit: one or more containers that share an IP address |
| Deployment | "Keep N identical pods running, and update them gradually" |
| ReplicaSet | What a Deployment uses underneath to keep the count |
| DaemonSet | "Run one copy on every node" |
| Service | One stable name and address in front of changing pods |
| Label and selector | Tags on objects, and the query that picks them |
| Namespace | A folder-like grouping |
| ConfigMap and Secret | Settings and passwords handed to pods |
| ServiceAccount | The identity a pod uses |
| PersistentVolume | Disk that outlives a pod |

A **manifest** is the YAML file that describes an object. `kubectl apply -f file.yaml` sends it to the API server.

## What happens when you apply a Deployment

1. The API server saves your wish in etcd.
2. A controller sees 3 pods wanted and 0 existing, so it creates 3 pod records.
3. The scheduler gives each pod a node.
4. The kubelet on that node starts the containers.
5. If a node dies, the count drops, and the loop creates replacements elsewhere.
