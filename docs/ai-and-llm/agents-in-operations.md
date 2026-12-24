# Agents in Operations

## Kagent: an AI operator inside the cluster

- **Source:** [How to Deploy an AI Agent in Kubernetes (Kagent)](https://www.youtube.com/shorts/CeOsIjO0gzk)
- **Source Claims:** Kagent is an open-source agent configured in YAML with scoped permissions. It runs the same kubectl diagnostics a person would (example: a Service selector that matches no pods, so endpoints are empty), proposes a fix and waits for approval.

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
