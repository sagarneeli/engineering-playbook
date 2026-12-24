# Reliability

## Before you start

Basics: [Kubernetes from zero](../foundations/kubernetes.md).

**Disaster recovery** means getting back after losing something big: a cluster, a region, a database.

| Term | Plain meaning |
|---|---|
| Manifest | A YAML file describing what should run |
| GitOps | Keeping manifests in Git and having a tool apply them to the cluster |
| State or persistent data | What your app has written: orders, users, files |
| PersistentVolume | Disk attached to pods that outlives them |
| Snapshot | A copy of a disk or database at one moment |
| Velero | A tool that backs up Kubernetes objects and volumes |
| Region | A separate geographic location of a cloud provider |
| RPO | Recovery point objective: how much recent data you can afford to lose, in time |
| RTO | Recovery time objective: how long you can afford to be down |
| Restore drill | Practising recovery to prove the backup works |

**How it fits:** manifests rebuild *what runs*; backups bring back *what it knew*. You need both, stored somewhere the disaster cannot reach.


## Kubernetes disaster recovery: config vs. data, RPO/RTO, tested restores

- **Source:** [Disaster Recovery in Kubernetes](https://www.youtube.com/shorts/NDABiL0N6Dw)
- **Source Claims:** Manifests recreate workloads but not data, so you need two backups (config and persistent data), stored outside the cluster. RPO bounds acceptable data loss and sets backup frequency. RTO bounds restore time. Backups are worthless until restores are tested end to end.

### Start here

Git holds your manifests, so you can recreate deployments. It does not hold your customers' orders. Recovery needs **both**.

| What | Where it lives | How to back up |
|---|---|---|
| Object definitions | etcd and Git | Git, Velero |
| Database rows, files | Volumes and databases | Snapshots, database log shipping |
| Secrets | Secret store | Its own backup |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  L["① last good backup"] -->|"data lost: RPO"| X["② disaster"]
  X -->|"downtime: RTO"| R["③ service restored"]
```

**Two numbers to agree with the business.** RPO: how much recent data may be lost, which sets how often you back up. RTO: how long you may be down, which sets how automated and practised recovery must be.

**Restore order:** cluster, then operators and storage classes, then data, then applications, then verification with a real user action. Run this on a schedule in an empty environment and time it.

### Going deeper

**Under-the-Hood Mechanics**

- Cluster state lives in etcd (API objects); workload state lives in PVs (CSI volumes), external DBs, and object stores. GitOps (Argo CD / Flux) makes config reproducible. Velero-style tools snapshot API objects plus CSI VolumeSnapshots.
- Consistency: a CSI snapshot is crash-consistent unless the app quiesces. Databases need app-consistent backups (pg_basebackup plus WAL archive, or a pre-snapshot hook), otherwise a restore may need recovery or be corrupt.
- RPO is bound by the *slowest* link: snapshot interval, cross-region replication lag, and WAL shipping. RTO is bound by: cluster provisioning, image pulls (registry reachable? images mirrored?), PV restore time (lazy vs. full copy), DNS/traffic cutover, and cache and index warmup.
- Dependencies hide outside the manifests: secrets (external secrets store), CRDs and operators (ordering), cloud IAM bindings, certificates, DNS.

**AI / Applied AI Production Mapping**

- AI state is more than one database: model weights/artifacts (object store, immutable, easy), vector index (rebuildable from source embeddings, but re-embedding cost and time can blow RTO), feature store, prompt/eval configs, conversation or session store (RPO-sensitive), fine-tune checkpoints.
- Key decision per datastore: *restore* vs. *rebuild*. A 2B-vector HNSW index may take hours to rebuild and cost real money in embedding calls, so snapshot it (Qdrant/Weaviate/pgvector backups) and track embedding-model version alongside, because restoring vectors from a different embedding model silently corrupts retrieval.
- Recovery on GPU fleets: the new region may lack GPU quota or the same SKU. RTO then depends on capacity, not backups, so pre-reserve capacity or accept a degraded mode (smaller or quantized model, fewer replicas).
- Cold start dominates RTO: 100+ GB weights pulled from object storage onto fresh nodes. Pre-stage weights in the DR region and use node-local caches.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  subgraph PRIMARY["Primary region"]
    ETCD["etcd: API objects"]
    PVC["PVs: DB, vector index"]
    GIT["Git: manifests, GitOps source of truth"]
  end
  subgraph OFFSITE["Off-cluster storage"]
    CFG["① Config backup: Velero objects"]
    DATA["② Data backup: CSI snapshot plus WAL"]
    W["③ Model weights replicated to DR region"]
  end
  subgraph DR["DR region: new cluster"]
    NEW["④ Provision cluster plus GPU nodes"]
    APPLY["⑤ GitOps apply: CRDs, operators, workloads"]
    RESTORE["⑥ Restore PVs, replay WAL to target time"]
    VERIFY["⑦ Verify: create and fetch an order, run RAG smoke eval"]
    CUT["⑧ DNS / traffic cutover"]
  end
  ETCD -->|"snapshot every N min"| CFG
  PVC -->|"interval sets RPO"| DATA
  GIT --> APPLY
  CFG --> APPLY
  DATA --> RESTORE
  W --> NEW
  NEW --> APPLY --> RESTORE --> VERIFY --> CUT
  VERIFY -.->|"fail: restore untested or incompatible embedding version"| RESTORE
  NOQ["No GPU quota in DR region: RTO unbounded"]
  NEW -.-> NOQ
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class ETCD,GIT,CFG,APPLY,NEW,CUT ctrl
  class PVC,DATA,W,RESTORE,VERIFY data
  class NOQ err
```

**Production Config / Debugging**
```bash
# Velero: scheduled backup, offsite bucket, CSI snapshots, app-consistent via hooks
velero schedule create orders-15m --schedule="*/15 * * * *" --include-namespaces orders \
  --snapshot-volumes --ttl 168h --storage-location offsite-region-b
velero backup describe <name> --details      # check for PartiallyFailed and skipped volumes
# Restore drill into a scratch cluster (do this on a calendar, not during the incident)
velero restore create --from-backup <name> --namespace-mapping orders:orders-drill
kubectl -n orders-drill get pods,pvc ; kubectl -n orders-drill logs job/smoke-test
# Measure the real RTO: timestamp every phase of the drill and record it
```
```yaml
# Pre-snapshot quiesce hook (Velero annotation on the DB pod)
metadata:
  annotations:
    pre.hook.backup.velero.io/command: '["/bin/bash","-c","psql -c \"CHECKPOINT\" && fsfreeze -f /var/lib/postgresql"]'
    post.hook.backup.velero.io/command: '["/bin/bash","-c","fsfreeze -u /var/lib/postgresql"]'
```

**Staff-Level Trade-Offs and Pitfalls**

- RPO and RTO cost grows non-linearly: 15 min RPO async replication is cheap; near-zero RPO needs synchronous replication (latency tax on every write).
- Backups in the same account or cluster share a blast radius (ransomware, credential compromise, accidental deletion). Use separate accounts, object lock, and immutable retention.
- "Restore works" must include the *application* contract: embedding-model version, schema migrations, secrets and certs.
- Drift between prod and the DR manifests grows silently. Keep DR on the same GitOps path with periodic automated drills.
- Degraded-mode planning is an architectural feature for AI: pre-decide which model tier and features you serve with 20% of the GPUs.

## Quiz

1. Region failure. Your Velero restore succeeds in 40 min, but the RAG service returns irrelevant answers after cutover. Tracing shows the vector index restored from last night's snapshot while the embedding service has since moved to a new model version. What went wrong and how do you prevent it?
2. Business states RPO = 5 min, RTO = 30 min for a chat product (Postgres sessions, vector store, 70B model on 8×H100 replicas). Which components can you *rebuild*, which must you *replicate*, and what is the biggest threat to the 30 min RTO?
3. A CSI snapshot of your Postgres PV restores but the DB needs 25 min of crash recovery and loses acknowledged transactions. What do you change in the backup design?

??? success "Answer key (try the quiz first)"

    1. Config and data restored but *semantic version coupling* was ignored: vectors from model A queried with model B embeddings are incompatible. Fix: store embedding model ID in index metadata and gate cutover on a retrieval smoke eval (known queries, expected hits); keep embedding service versions in the same GitOps/backup set; re-embed or restore a matching snapshot. Passing pod-readiness checks proved nothing.
    2. Replicate: Postgres sessions (5 min RPO means streaming or async replica with tight lag alerting), vector store (snapshot plus replicate if rebuild exceeds RTO). Rebuild: stateless services, gateways, caches. Model weights: pre-stage in the DR region (immutable, cheap to replicate). Biggest RTO threat: GPU capacity and 100+ GB weight loading on new nodes. Pre-reserved capacity, node-local weight caches, and a degraded smaller-model mode beat any backup tuning.
    3. The snapshot was crash-consistent, not app-consistent. Use pre-snapshot quiesce hooks or, better, native DB backup with WAL archiving (PITR) so recovery replays to a precise target time and meets the stated RPO. Runner-up (more frequent snapshots) lowers exposure but never fixes consistency, and adds I/O load.

## Hands-on lab

**Goal:** Model recovery from backups and see what sets RPO and RTO.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28, kind 0.33; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/reliability.py`. Read it before running and predict the output.

```python
--8<-- "reliability.py"
```

### 2. Run the experiments

#### Experiment 1

**Hourly snapshots.**

```bash
python3 labs/reliability.py 60 none 30
```

```text
snapshot every 60m, wal=False: lose 17 min of orders, back in 55 min
```

#### Experiment 2

**Add continuous log shipping.** Data loss drops; recovery time does not.

```bash
python3 labs/reliability.py 60 wal 30
```

```text
snapshot every 60m, wal=True: lose 1 min of orders, back in 55 min
```

#### Experiment 3

**Bigger dataset.** RTO is now dominated by the data restore.

```bash
python3 labs/reliability.py 60 wal 120
```

```text
snapshot every 60m, wal=True: lose 1 min of orders, back in 145 min
```

### 3. Change it yourself

- Add a step where GPU quota in the recovery region takes 240 minutes. What dominates?
- Make one in ten restores fail and compute expected RTO.
- Write the runbook order: which objects must exist before which?

### 4. Explain it back

1. Which of RPO and RTO does backup frequency change?
2. Why is Git not a data backup?
3. When did you last restore one of your own backups?

### Try it on real tools (optional)

Needs kind (`brew install kind`). Proves that manifests restore and data does not:

```bash
kind create cluster --name dr --wait 120s
until kubectl get serviceaccount default >/dev/null 2>&1; do sleep 2; done
kubectl create cm app --from-literal=v=1 --dry-run=client -o yaml > /tmp/app.yaml   # the manifest you keep in Git
kubectl apply -f /tmp/app.yaml
kubectl run w --image=nginx && kubectl wait --for=condition=Ready pod/w --timeout=180s
kubectl exec w -- sh -c "echo order-42 > /usr/share/nginx/html/orders"
kind delete cluster --name dr && kind create cluster --name dr --wait 120s
until kubectl get serviceaccount default >/dev/null 2>&1; do sleep 2; done
kubectl apply -f /tmp/app.yaml       # config is back
kubectl get pod w                    # the workload and its data are not
kind delete cluster --name dr
```
