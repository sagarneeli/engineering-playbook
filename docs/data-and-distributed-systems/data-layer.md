# Data Layer

## Before you start

Basics: [databases](../foundations/databases.md).

| Term | Plain meaning |
|---|---|
| Full scan | Reading every row to find matches |
| Tree, node, leaf | A branching structure; each box is a node; bottom boxes are leaves |
| Disk page | The fixed-size block a database reads at once, often 8 KB |
| Range query | Asking for everything between two values |
| Query plan | How the database intends to run your query, shown by `EXPLAIN` |
| Hash function | Turns any input into a number that looks random but is repeatable |
| Bit array | A long row of 0s and 1s |
| False positive | "Maybe present" when it is not |
| Point-in-time recovery | Restore a backup, then replay changes up to a chosen moment |
| Foreign key | A column that must refer to a row in another table |


## B+ tree indexes

- **Source:** [How Database Indexing Works (see also: B-Tree vs B+ Tree)](https://www.youtube.com/shorts/b3bBGEzi4lg)
- **Source Claims:** An index is a sorted copy of a column with row pointers, searched through a tree; a few levels cover 10 million rows. Every index must be maintained on write and pages split when full. A B tree keeps data in every node; a B+ tree keeps data in linked leaves, which makes ranges cheap and fan-out larger. Postgres and MySQL "B-tree" indexes are essentially B+ trees. Second source: [B-Tree vs B+ Tree](https://www.youtube.com/shorts/_2WPVe4dw_8).

### Start here

Without an index, finding one email among 10 million rows means reading them all. An index is a **sorted copy** of that column with pointers back to the rows, arranged as a tree.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  R["root: below m, or m and above?"] --> L["inner: a to f, g to l"]
  R --> Q["inner: m to s, t to z"]
  L --> A["leaf: a to f, row pointers"]
  L --> B["leaf: g to l"]
  Q --> C["leaf: m to s"]
  Q --> D["leaf: t to z"]
```

In a B+ tree each leaf also links to the next one, so a range scan walks sideways without going back up.

**Why so shallow.** Each node is a disk page holding hundreds of keys. With 200 per page, three levels reach 8 million entries. So a lookup reads a few pages instead of hundreds of thousands.

| | B tree | B+ tree |
|---|---|---|
| Row data | In every node | Only via leaves |
| Range query | Walk up and down | Follow leaf links |

**The price:** each insert or update must also change every affected index. Add indexes for queries you run, and check the plan with `EXPLAIN`.

### Going deeper

**Under-the-Hood Mechanics**

- Cost is page reads, not comparisons; upper levels are usually cached, so leaf and heap fetches dominate.
- A Postgres index scan still visits the heap unless the index covers the query and the visibility map allows index-only.
- Random keys (UUIDv4) scatter inserts and cause page splits; time-ordered keys keep them local.

**AI / Applied AI Production Mapping**

- Vector search uses different structures (HNSW, IVF), but the same trade: faster reads for memory and write cost. Metadata filters (tenant_id) still want B-tree indexes, and filtered ANN can lose recall if the filter is applied after search.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  Q["① WHERE name = Nina"]
  R["② root: signposts"]
  L["③ one leaf block"]
  H["④ fetch row"]
  W["insert into full leaf: page split"]
  Q --> R --> L --> H
  L -->|"range: follow leaf link"| L
  W -.-> L
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class Q ctrl
  class R,L,H data
  class W err
```

**Production Config / Debugging**
```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM users WHERE name = 'Nina';
CREATE INDEX CONCURRENTLY idx_users_name ON users (name);   -- avoids blocking writes
SELECT relname, indexrelname, idx_scan FROM pg_stat_user_indexes ORDER BY idx_scan;  -- unused indexes
```

**Staff-Level Trade-Offs and Pitfalls**

- Each index taxes writes and vacuum.
- A failed CONCURRENTLY build leaves an invalid index you must drop.

## Bloom filters

- **Source:** [What Is a Bloom Filter?](https://www.youtube.com/shorts/ZSFSA1Tx6lk)
- **Source Claims:** A bit array plus several hashes. Any zero bit means definitely absent; all ones means maybe present, so check the database. About 5 billion bits (about 600 MB) covers 500 million usernames.

### Start here

"Is this username taken?" asked millions of times usually ends in "no", and each "no" still costs a database lookup. A **Bloom filter** answers "definitely not" from memory.

Ten bits, two hashes. Adding *alice* sets bits 2 and 7. Adding *bob* sets 4 and 7.

| Check | Bits | All set? | Answer |
|---|---|---|---|
| alice | 2, 7 | yes | maybe, look it up |
| carol | 1, 4 | no | definitely not |
| dave | 2, 4 | yes | maybe (a false positive) |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  Q["① is carol taken?"] --> F{"② any bit zero?"}
  F -->|"yes"| N["③ free, no database call"]
  F -->|"no"| DB["④ check the database"]
```

It never says "no" for something that was added, because bits are only ever set. For the same reason a plain filter cannot delete. About 10 bits per item gives roughly 1% false positives.

### Going deeper

**Under-the-Hood Mechanics**

- False-positive rate is about (1 - e^(-kn/m))^k; the optimum k is (m/n) ln 2.
- Plain filters cannot delete; use counting or cuckoo filters, or rebuild.
- Filling past the design capacity degrades quickly.

**AI / Applied AI Production Mapping**

- Skip lookups for missing keys (cache penetration), dedupe crawled documents before embedding, and LSM stores use them to skip files.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  K["① key"]
  H["② k hashes"]
  B["③ bit array"]
  N["any zero: absent, skip DB"]
  M["all ones: ask DB"]
  F["overfilled: most lookups hit DB"]
  K --> H --> B
  B --> N
  B --> M
  B -.-> F
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class H ctrl
  class K,B,N,M data
  class F err
```

**Production Config / Debugging**
```bash
redis-cli BF.RESERVE usernames 0.01 500000000    # needs Redis Bloom support
redis-cli BF.ADD usernames john
redis-cli BF.EXISTS usernames alan
```

**Staff-Level Trade-Offs and Pitfalls**

- A filter is only safe if every write adds to it; a missed add gives a false "absent". A username check still needs a unique constraint.

## Point-in-time recovery after a bad DELETE

- **Source:** [How Do You Recover 10 Million Deleted Users!](https://www.youtube.com/shorts/cb5SlJOBBOQ)
- **Source Claims:** Roll back if uncommitted. Otherwise restore last night's backup to a new server, replay the WAL or binlog to just before the delete, export only the affected tables and re-insert, parents first. Log archiving must have been on beforehand.

### Start here

Someone runs `DELETE FROM orders` without a WHERE clause, and it commits. Replicas copy it at once, so **replication is not a backup**.

You need two things prepared earlier: a full backup, and the log of every change since.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  B["① backup at 02:00"] --> W["② replay log 02:00 to 14:59:59"]
  W --> S["③ separate recovery server"]
  X["delete at 15:00"] -.->|"stop before this"| W
  S --> E["④ export lost rows"] --> P["⑤ insert into production"]
```

**Why a separate server.** Restoring over production would also throw away every good order placed after 15:00.

**Order of reinsertion.** Parents before children: customers, then orders, then order lines, or foreign keys reject them. Find the exact time or transaction of the delete in the logs first. Practise this before you need it.

### Going deeper

**Under-the-Hood Mechanics**

- Physical base backup plus continuous WAL; recovery_target_time stops replay before the bad transaction.
- Cascading foreign keys delete child rows too. Reconcile rows changed since the target time.

**AI / Applied AI Production Mapping**

- The same applies to conversation stores and vector metadata; rows restored without matching embeddings leave retrieval inconsistent.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  B["① midnight base backup"]
  W["② archived WAL"]
  R["③ new recovery server"]
  S["④ replay to 10:59"]
  E["⑤ export lost rows"]
  P["⑥ insert into production"]
  X["no WAL archive: lose the morning"]
  B --> R --> S --> E --> P
  W --> S
  W -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class R,S ctrl
  class B,W,E,P data
  class X err
```

**Production Config / Debugging**
```ini
archive_mode = on
archive_command = 'aws s3 cp %p s3://wal-bucket/%f'   # prefer pgBackRest or wal-g in production
# on the recovery server, plus restore_command and an empty recovery.signal file:
recovery_target_time = '2026-12-24 10:59:00-05'
```

**Staff-Level Trade-Offs and Pitfalls**

- Restoring over production destroys newer writes.
- Practise it; recovery time grows with WAL volume.

## Quiz

1. A tenant-filtered query is slow though name is indexed. What do you inspect and change?
2. A Bloom filter in front of the user DB now passes 40% of missing keys. Why, and what do you do?
3. A DELETE ran 3 hours ago and writes continue. Give the recovery order and the traps.

??? success "Answer key (try the quiz first)"

    1. EXPLAIN with buffers, then a composite index (tenant_id, name). A single-column index scans other tenants' rows.
    2. More keys than designed for. Rebuild larger (or use a scalable filter). Adding hashes to a full array makes it worse.
    3. Stop further damage, restore to a new server, replay to just before the delete, restore parents then children, reconcile later changes. Restoring in place loses three hours of writes.

## Hands-on lab

**Goal:** See an index change a query plan, measure Bloom filter false positives, and undo a bad DELETE by replaying a log.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28 where used; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/data-layer.py`. Read it before running and predict the output.

```python
--8<-- "data-layer.py"
```

### 2. Run the experiments

#### Experiment 1

**B+ tree index.** Same query before and after adding an index. Watch the plan go from SCAN to SEARCH. Your timings will differ.

```bash
python3 labs/data-layer.py index
```

```text
no index     9.533 ms   plan: SCAN orders
indexed      0.002 ms   plan: SEARCH orders USING INDEX i_email (email=?)
```

#### Experiment 2

**Bloom filter, small.** 4 bits per item.

```bash
python3 labs/data-layer.py bloom 4
```

```text
4 bits/item: false negatives=0  false positives=26.06%
```

#### Experiment 3

**Bloom filter, larger.** More memory, fewer false positives, still zero false negatives.

```bash
python3 labs/data-layer.py bloom 10
```

```text
10 bits/item: false negatives=0  false positives=0.81%
```

#### Experiment 4

**Point-in-time recovery.** Backup alone loses new rows, full replay repeats the DELETE, stopping just before it is right. Note that the row written after the mistake (erin) is not in the recovered state.

```bash
python3 labs/data-layer.py pitr
```

```text
backup only     : {1: 'alice', 2: 'bob'}
replay to t=30  : {1: 'alice', 2: 'bob', 3: 'carol', 4: 'dan'}
replay to latest: {5: 'erin'}
```

### 3. Change it yourself

- In `index()`, query `where lower(email)=...`. Does the index still get used? Why not?
- Pass `hashes` as 1, then 20, in `bloom`. Find where false positives are lowest and compare with the formula k = (m/n) ln 2.
- In `pitr`, write code that also recovers `erin` without bringing back the delete.

### 4. Explain it back

1. Why does a full scan get slower with table size while the index lookup barely does?
2. Why can a Bloom filter never give a false negative?
3. What limits how close to the bad DELETE you can restore?

### Try it on real tools (optional)

Needs Docker.

```bash
docker run -d --name lab-pg -e POSTGRES_HOST_AUTH_METHOD=trust postgres:16
until docker exec lab-pg pg_isready -h 127.0.0.1 -q; do sleep 1; done
docker exec -i lab-pg psql -U postgres <<'SQL'
create table o as select g id, 'u'||g||'@x.io' email from generate_series(1,1000000) g;
analyze o;
explain (analyze, buffers) select * from o where email='u999999@x.io';
create index on o(email);
explain (analyze, buffers) select * from o where email='u999999@x.io';
SQL
docker rm -fv lab-pg
```
