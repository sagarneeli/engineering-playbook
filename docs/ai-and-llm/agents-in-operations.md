# Agents in Operations

## Before you start

Basics: [Kubernetes from zero](../foundations/kubernetes.md) and [language models](../foundations/language-models.md).

**Operations** is keeping running software healthy. **On call** means being the person who is alerted when it breaks.

| Term | Plain meaning |
|---|---|
| Operator or in-cluster agent | A program running inside the cluster that manages things in it |
| Service and endpoints | A stable address, and the list of pods behind it |
| Label and selector | A tag on a pod, and the query a Service uses to find pods by tag |
| Patch | A small change to an existing object |
| RBAC | Rules for which identity may do which action |
| Human in the loop | A person must approve before anything changes |
| Audit log | A record of who did what |

**The chain to understand first:** traffic goes to a Service, the Service picks pods by label, and if no label matches there is nowhere to send requests.


## Kagent: an AI operator inside the cluster

- **Source:** [How to Deploy an AI Agent in Kubernetes (Kagent)](https://www.youtube.com/shorts/CeOsIjO0gzk)
- **Source Claims:** Kagent is an open-source agent configured in YAML with scoped permissions. It runs the same kubectl diagnostics a person would (example: a Service selector that matches no pods, so endpoints are empty), proposes a fix and waits for approval.

### Start here

Much on-call work is the same loop: look at objects, form a guess, check it, change something. An in-cluster agent can run the looking and guessing, while a person keeps the right to say yes to changes.

**The example fault.** A Service finds its pods by **labels**. If the selector says `app: web` but the pods are labelled `app: webapp`, nothing is wrong with any pod, yet the Service has no endpoints and every request fails.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant P as Person
  participant A as Agent in cluster
  participant K as Kubernetes API
  P->>A: ① the web app is unreachable
  A->>K: ② get service, get endpoints
  K-->>A: ③ selector app=web, endpoints empty
  A->>K: ④ get pods with labels
  K-->>A: ⑤ pods carry app=webapp
  A->>P: ⑥ cause and proposed patch
  P->>A: ⑦ approve
  A->>K: ⑧ patch service, then verify endpoints
```

**Permissions are the real design.** The agent has a ServiceAccount, and RBAC decides what it can do.

| Level | Verbs | Risk if it is wrong or tricked |
|---|---|---|
| Diagnose | get, list, watch | Reads things it should not, such as Secrets |
| Fix with approval | patch on named resource types | A person approves a bad change |
| Fix alone | patch, delete | Outage at machine speed |

**Watch for** log lines and annotations: they are input the agent reads, and anyone who can write them can try to steer it. Approval screens should show the exact change, not the agent's summary of it.

### Going deeper

**Under-the-Hood Mechanics**

- The agent's power equals its ServiceAccount RBAC. Read verbs for diagnosis; writes behind approval.

**AI / Applied AI Production Mapping**

- Logs and events are attacker-influenced text. An agent with private data, untrusted input and an external channel is the dangerous combination.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  U["① user: app unreachable"]
  S["② read Service selector"]
  E["③ endpoints empty"]
  L["④ compare pod labels"]
  P["⑤ propose patch"]
  H["⑥ human approves"]
  W["⑦ apply"]
  X["denied: no change"]
  U --> S --> E --> L --> P --> H --> W
  H -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class H ctrl
  class U,S,E,L,P,W data
  class X err
```

**Production Config / Debugging**
```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata: { name: agent-readonly, namespace: web }
rules:
- apiGroups: ["", "apps", "discovery.k8s.io"]
  resources: ["pods", "services", "endpoints", "endpointslices", "deployments", "events"]
  verbs: ["get", "list", "watch"]
# manual check: kubectl get endpointslices -l kubernetes.io/service-name=web
```

**Staff-Level Trade-Offs and Pitfalls**

- Approval fatigue makes the gate meaningless. Under GitOps, have the agent open a pull request instead of patching live.

## Quiz

1. Your on-call agent is offered cluster-admin to "be more useful". Respond and give the design.
2. The agent patches a Service, and Argo reverts it minutes later. Why, and what should it do?
3. An agent suggests a fix based on a log line containing instructions. What is the risk and control?

??? success "Answer key (try the quiz first)"

    1. Namespace-scoped read access, approved and audited writes through a narrow tool or pull request. Cluster-admin turns one bad inference or injection into a cluster-wide incident.
    2. Git is the source of truth. Change the manifest by pull request. Disabling self-heal is the wrong fix.
    3. Injection. Treat logs as data, limit actions and egress, and show the evidence to the approver.

## Hands-on lab

**Goal:** Play the in-cluster operator: diagnose a broken Service and require approval before changing it.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28, kind 0.33; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/agents-in-operations.py`. Read it before running and predict the output.

```python
--8<-- "agents-in-operations.py"
```

### 2. Run the experiments

#### Experiment 1

**Denied.** The diagnosis is still useful; nothing changes.

```bash
python3 labs/agents-in-operations.py no
```

```text
1. selector: {'app': 'web'}
2. endpoints: []
3. pod labels: {'app': 'webapp'}
4. proposed patch: selector -> {'app': 'webapp'}
5. not approved: nothing changed
endpoints now: []
```

#### Experiment 2

**Approved.**

```bash
python3 labs/agents-in-operations.py yes
```

```text
1. selector: {'app': 'web'}
2. endpoints: []
3. pod labels: {'app': 'webapp'}
4. proposed patch: selector -> {'app': 'webapp'}
5. applied
endpoints now: ['web-1', 'web-2']
```

### 3. Change it yourself

- Add a second fault (wrong `targetPort`) and extend the diagnosis.
- Write an audit record for every step.
- Give the agent a read-only role and make applying a separate identity.

### 4. Explain it back

1. Which actions should never be automatic?
2. What RBAC would you give the agent?
3. How could a log line in a pod inject instructions into the agent?

### Try it on real tools (optional)

Needs kind.

```bash
kind create cluster --name lab --wait 120s
kubectl create deploy web --image=nginx
kubectl rollout status deploy/web
kubectl expose deploy web --port=80
kubectl patch svc web -p '{"spec":{"selector":{"app":"wrong"}}}'
sleep 3; kubectl get endpoints web # empty: diagnose it
kubectl get pods --show-labels
kubectl patch svc web -p '{"spec":{"selector":{"app":"web"}}}'
sleep 3; kubectl get endpoints web # fixed
kind delete cluster --name lab
```
