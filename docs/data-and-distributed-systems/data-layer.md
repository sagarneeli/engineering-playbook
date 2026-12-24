# Data Layer

## B+ tree indexes

- **Source:** [How Database Indexing Works (see also: B-Tree vs B+ Tree)](https://www.youtube.com/shorts/b3bBGEzi4lg)
- **Source Claims:** An index is a sorted copy of a column with row pointers, searched through a tree; a few levels cover 10 million rows. Every index must be maintained on write and pages split when full. A B tree keeps data in every node; a B+ tree keeps data in linked leaves, which makes ranges cheap and fan-out larger. Postgres and MySQL "B-tree" indexes are essentially B+ trees. Second source: [B-Tree vs B+ Tree](https://www.youtube.com/shorts/_2WPVe4dw_8).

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
