# Identity, Storage and Network Plumbing

## Before you start

This page covers three unrelated-looking things that sit under every application: proving identity, where files live, and how private machines reach the internet.

| Term | Plain meaning |
|---|---|
| Credential | Anything that proves who you are, such as a password or token |
| Token | A string that proves identity and usually expires |
| base64 | A way of writing bytes as text. Anyone can reverse it, so it is not encryption |
| Kubernetes Secret | An object for holding sensitive values, stored base64 encoded |
| ServiceAccount | The identity a pod has inside Kubernetes |
| Vault | A separate server that stores secrets and hands them out to callers it can verify |
| Role and policy | A named set of permissions, and the rules inside it |
| Sidecar | A helper container in the same pod as your app |
| Lease and TTL | How long a credential stays valid (time to live) |
| Image, container, volume | Packaged files; a running instance; storage that outlives the container |
| CI run | An automated build-and-test job |
| Private and public IP | An address only valid inside your network, and one reachable on the internet |
| NAT | Network address translation: a router swapping private addresses for its public one |
| Port | A number identifying one conversation or program on a machine |

See also [containers](../foundations/containers.md) and [networking](../foundations/networking.md).


## Vault with Kubernetes auth: workload identity instead of stored passwords

- **Source:** [How does your Kubernetes cluster work with HashiCorp Vault?](https://www.youtube.com/shorts/H5NR9Ocqhvc)
- **Source Claims:** Kubernetes Secrets are only base64 encoded. A pod authenticates to Vault with its ServiceAccount token; Vault validates it with the Kubernetes API, maps service account and namespace to a role and policy, and returns a short-lived Vault token. A Vault Agent sidecar fetches the credential into a shared memory volume. Vault can also issue temporary database credentials.

### Start here

An app needs a database password. Putting it in a Kubernetes Secret only encodes it; base64 is reversible by anyone who can read the object.

Vault asks a different question: not "what password do you have?" but "**can you prove which workload you are?**"

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant P as Pod
  participant V as Vault
  participant K as Kubernetes API
  participant DB as Database
  P->>V: ① here is my service account token
  V->>K: ② is it genuine, whose is it?
  K-->>V: ③ payments in namespace prod
  V->>DB: ④ create a temporary user
  V-->>P: ⑤ short-lived credential
  P->>DB: ⑥ connect
```

| Stored password | Issued credential |
|---|---|
| Lives for months | Expires in minutes or hours |
| Shared by many | One per workload |
| Hard to trace | Logged per issue |

Your app must cope with renewal: reread the file and reconnect before expiry.

### Going deeper

**Under-the-Hood Mechanics**

- Kubernetes auth uses the TokenReview API. Prefer projected, audience-bound, expiring tokens.
- Dynamic secrets have leases; if renewal stops, connections fail later.
- The app must re-read or reconnect after rotation; a connection pool keeps the old password.
- etcd encryption at rest is a separate control from RBAC on Secrets.

**AI / Applied AI Production Mapping**

- Give each workload its own role for vector DB and tool credentials; keep LLM provider keys in the gateway, not in agent pods (see [Isolation and Runtime](../ai-and-llm/isolation-and-runtime.md)).
- Vault is on the cold-start path: 200 replicas scaling up authenticate at once.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant A as Vault Agent sidecar
  participant V as Vault
  participant K as Kubernetes API
  participant F as shared memory volume
  participant App as payment app
  A->>V: ① login with service account JWT and role
  V->>K: ② TokenReview
  K-->>V: ③ valid, namespace and service account
  V-->>A: ④ short-lived Vault token per policy
  A->>V: ⑤ read database credential
  V-->>A: ⑥ dynamic user and password with lease
  A->>F: ⑦ write file
  App->>F: ⑧ read and connect to Postgres
  Note over A,V: failure path: lease not renewed, auth errors at expiry
```

**Production Config / Debugging**
```yaml
metadata:
  annotations:
    vault.hashicorp.com/agent-inject: "true"
    vault.hashicorp.com/role: "payments"
    vault.hashicorp.com/agent-inject-secret-db: "database/creds/payments"
spec: { serviceAccountName: payment-service }
# Debug: kubectl logs <pod> -c vault-agent-init ; vault read auth/kubernetes/role/payments
```

**Staff-Level Trade-Offs and Pitfalls**

- Whoever can create pods with that ServiceAccount inherits its access.
- Vault is a startup dependency: plan HA, client backoff and caching.
- Anyone who can exec into the pod can read the secret file.

## Why deleted containers leave disk behind

- **Source:** [Why Docker Still Uses Disk After You Delete Containers?](https://www.youtube.com/shorts/6dzjd6wk1EE)
- **Source Claims:** The official Postgres image declares a VOLUME, so each throwaway container creates an anonymous volume. docker rm removes the writable layer but not the volume, and docker system prune skips volumes unless --volumes is given. 200 CI runs at about 500 MB leave about 100 GB. Use docker rm -v or docker run --rm, and docker volume prune (anonymous volumes by default).

### Start here

A container has a thin writable layer that disappears with it. A **volume** is storage kept deliberately outside that layer. Some images, including Postgres, declare one, so Docker creates a volume even if you did not ask.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  R["① docker run postgres"] --> C["② container and writable layer"]
  R --> V["③ anonymous volume, a random name"]
  D["④ docker rm"] -->|"removes"| C
  D -.->|"leaves"| V
```

| Command | Removes anonymous volume? |
|---|---|
| `docker rm x` | No |
| `docker rm -v x` | Yes |
| `docker run --rm` | Yes, on exit |
| `docker system prune` | Only with `--volumes` |

Leaving data behind is deliberate: deleting a database because a container was removed would be worse. Check `docker system df` to see what is using space.

### Going deeper

**Under-the-Hood Mechanics**

- Image layers are shared and read-only (overlayfs); the writable layer is per container; volumes have an independent lifecycle.
- Build cache and container logs are the other common disk consumers.
- Kubernetes analogues: retained PVs, emptyDir, image garbage collection, ephemeral-storage eviction.

**AI / Applied AI Production Mapping**

- GPU nodes pull multi-GB CUDA images and weights; a full disk triggers DiskPressure eviction of expensive pods.
- Model caches on hostPath grow forever without an eviction policy.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  IMG["① image layers: shared, read-only"]
  WL["② writable layer"]
  VOL["③ anonymous volume from VOLUME instruction"]
  RM["④ docker rm"]
  LEAK["⑤ orphaned volumes accumulate"]
  IMG --> WL
  IMG --> VOL
  RM -->|"deletes"| WL
  RM -.->|"keeps, by design"| VOL
  VOL -.-> LEAK
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class RM ctrl
  class IMG,WL,VOL data
  class LEAK err
```

**Production Config / Debugging**
```bash
docker system df -v                 # what is using space
docker volume ls -f dangling=true
docker volume prune                 # anonymous only; review before adding --all
docker run --rm ...                 # CI containers clean up after themselves
kubectl describe node <n> | grep -iE 'DiskPressure|ephemeral'
```

**Staff-Level Trade-Offs and Pitfalls**

- Keeping volumes by default protects real data; automated pruning on a shared host can destroy it.
- Set ephemeral-storage requests and limits so one pod cannot fill a GPU node.

## NAT: many private addresses behind one public IP

- **Source:** [How NAT Lets Multiple Devices Share One IP](https://www.youtube.com/shorts/x_gawkBbIpg)
- **Source Claims:** A router rewrites the private source address to its public IP, usually keeps the source port, records a mapping, reverses the rewrite on replies, and picks a new port if two devices collide.

### Start here

There are too few IPv4 addresses for every device, so a home or office shares one public address. The router keeps a table so replies find their way back.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant L as Laptop 192.168.1.5
  participant R as Router, public 203.0.113.9
  participant S as Server
  L->>R: ① from .5 port 51000
  R->>R: ② note the mapping
  R->>S: ③ from 203.0.113.9 port 51000
  S-->>R: ④ reply to 203.0.113.9 port 51000
  R-->>L: ⑤ forward to .5
```

| Consequence | Why |
|---|---|
| Outsiders cannot simply connect in | No mapping exists yet |
| Idle connections can drop | Mappings expire |
| Busy gateways run out of ports | About 64,000 per destination address and port |

In clouds this appears as NAT gateway port exhaustion when a service opens a new connection for every call to the same API. Reuse connections.

### Going deeper

**Under-the-Hood Mechanics**

- Linux implements this with netfilter and conntrack, keyed by the 5-tuple with idle timeouts.
- There are finite source ports per destination, so heavy fan-out to one endpoint exhausts them.
- Pod egress is often SNATed to the node IP, then again at a cloud NAT gateway.

**AI / Applied AI Production Mapping**

- Agent and RAG services open many connections to a few LLM API hostnames, the exact port-exhaustion shape. Pool and reuse connections.
- Long silent gaps in a stream can exceed NAT idle timeouts and drop it. Send SSE keepalives.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  P["① pod 10.0.1.5 port 50001"]
  N["② NAT: rewrite source to public IP"]
  T["③ conntrack entry"]
  S["④ LLM API"]
  X["ports exhausted or entry expired"]
  P --> N --> S
  N --> T
  S -->|"⑤ reply matched and rewritten"| N
  N -->|"⑥ delivered"| P
  N -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class T ctrl
  class P,N,S data
  class X err
```

**Production Config / Debugging**
```bash
sysctl net.netfilter.nf_conntrack_count net.netfilter.nf_conntrack_max
conntrack -S                        # insert_failed and drop counters
ss -tan state time-wait | wc -l
# AWS: watch NAT gateway ErrorPortAllocation and IdleTimeoutCount
```

**Staff-Level Trade-Offs and Pitfalls**

- Connection reuse beats adding NAT IPs, though both help.
- Private endpoints avoid NAT cost and limits for supported providers.

## Quiz

1. After scaling an agent service from 20 to 200 pods, calls to one LLM API intermittently time out on connect. CPU and memory are fine. Diagnose.
2. A dynamic Postgres credential rotates hourly and the service throws auth errors at minute 60. Why, and two fixes.
3. CI GPU runners hit DiskPressure every two weeks with no containers present. What is the cause and the safe fix?

??? success "Answer key (try the quiz first)"

    1. NAT source-port or conntrack exhaustion from many new connections to one destination. Confirm with NAT error metrics; fix with connection pooling and HTTP/2, then more NAT IPs or a private endpoint. Raising client timeouts only hides it.
    2. The pool cached the old password past lease expiry. Recycle connections with a max lifetime shorter than the lease and re-read the file, or have the agent signal the app on renewal.
    3. Orphaned anonymous volumes (or build cache). Run containers with --rm and schedule docker volume prune on disposable runners. A blind system prune --volumes on a shared host risks real data.

## Hands-on lab

**Goal:** Issue short-lived credentials, find leftover volumes, and run out of NAT ports.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28 where used; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/identity-storage-and-network-plumbing.py`. Read it before running and predict the output.

```python
--8<-- "identity-storage-and-network-plumbing.py"
```

### 2. Run the experiments

#### Experiment 1

**Short-lived credential, never renewed.**

```bash
python3 labs/identity-storage-and-network-plumbing.py lease 30 none
```

```text
ttl=30 renew=False: failed calls 14/20
```

#### Experiment 2

**Renewed at one third of TTL remaining.**

```bash
python3 labs/identity-storage-and-network-plumbing.py lease 30 renew
```

```text
ttl=30 renew=True: failed calls 0/20
```

#### Experiment 3

**NAT, moderate load** to one destination.

```bash
python3 labs/identity-storage-and-network-plumbing.py nat 200 60
```

```text
200/s held 60s needs 12,000 ports of 64,000 -> OK
```

#### Experiment 4

**New connection per request.** Ports run out. Connection reuse fixes it.

```bash
python3 labs/identity-storage-and-network-plumbing.py nat 2000 60
```

```text
2000/s held 60s needs 120,000 ports of 64,000 -> EXHAUSTED
```

### 3. Change it yourself

- Make the issuer unavailable from t=40 to t=70. Which TTL survives?
- Add a second public IP to `nat`.
- Compute how many ports keep-alive saves at 2,000 requests per second and 100 ms each.

### 4. Explain it back

1. What does a pod present to Vault to prove who it is?
2. Why is a dynamic database user safer than a stored password?
3. Why does `docker rm` leave some data behind?

### Try it on real tools (optional)

The volume leak, with Docker:

```bash
docker run -d --name lab-db -e POSTGRES_HOST_AUTH_METHOD=trust postgres:16
vol=$(docker inspect lab-db -f '{{(index .Mounts 0).Name}}')
docker rm -f lab-db
docker volume ls -qf dangling=true | grep "$vol"    # the data volume is still there
docker volume rm "$vol"
```

This removes only the volume you just created. `docker volume prune` would delete other unused volumes too.
