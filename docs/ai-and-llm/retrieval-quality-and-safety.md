# Retrieval Quality and Safety

## Retrieval metrics: recall@k, precision@k, MRR, NDCG

- **Source:** [RAG Retrieval Metrics Explained](https://www.youtube.com/shorts/1M24UHWL41A)
- **Source Claims:** Recall@k: how many of all relevant documents made the top results. Precision@k: how many of the top results are relevant. MRR: how high the first relevant one ranks. NDCG: whether relevant documents rank above irrelevant ones.

**Under-the-Hood Mechanics**

- MRR looks only at the first hit; NDCG handles graded relevance and position discounting.
- All need labelled query-document pairs. Unlabelled relevant documents distort recall.

**AI / Applied AI Production Mapping**

- Separate retrieval metrics from answer metrics to see which stage failed. Run them in CI and on sampled production queries.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  G["① labelled questions"]
  R["② retriever"]
  RR["③ reranker"]
  MET["④ recall, precision, MRR, NDCG"]
  GATE["⑤ release gate"]
  X["regression blocks deploy"]
  G --> R --> RR --> MET --> GATE
  GATE -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class MET,GATE ctrl
  class G,R,RR data
  class X err
```

**Production Config / Debugging**
```python
def recall_at_k(got, rel, k): return len(set(got[:k]) & rel) / len(rel)
def mrr(got, rel): return next((1/i for i, d in enumerate(got, 1) if d in rel), 0.0)
assert recall_at_k(["a","b","c"], {"c","z"}, 3) == 0.5 and mrr(["a","b","c"], {"c"}) == 1/3
```

**Staff-Level Trade-Offs and Pitfalls**

- Averages hide failing query types. Report per slice.

## More context is not better

- **Source:** [Why More Context is KILLING Your LLM Responses](https://www.youtube.com/shorts/TXuYu-RkSkI)
- **Source Claims:** Long inputs suffer "lost in the middle": details there get missed. Retrieving only the needed pages (the example: 500 tokens instead of 30,000) cuts cost, latency and conflicting information.

**Under-the-Hood Mechanics**

- Position and distractors affect answers; rerankers push the best evidence to the edges and cut noise.

**AI / Applied AI Production Mapping**

- Long context wins when the whole document is needed and small; retrieval wins for large corpora. Prompt caching changes the cost side but not the noise.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  Q["① incident question"]
  ST["② stuff all runbooks"]
  RT["③ retrieve and rerank 3 sections"]
  M["④ model"]
  X["key line lost in the middle"]
  Q --> RT --> M
  Q -.-> ST -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class Q ctrl
  class RT,M data
  class ST,X err
```

**Production Config / Debugging**
```text
candidates = hybrid_search(q, k=50)
context    = rerank(q, candidates)[:5]     # log token count and source ids
```

**Staff-Level Trade-Offs and Pitfalls**

- Retrieval can miss. Allow the model to say the context is insufficient.

## Access control before retrieval

- **Source:** [AI Security: Preventing Data Leaks in RAG](https://www.youtube.com/shorts/3sM_XmXZnDI)
- **Source Claims:** A support bot returned another customer's invoice because one store held everything and retrieval was unfiltered. Filter by the customer ID from the login session, never from the prompt; test like an attacker, including direct download links, caches and conversation history; fetch exact records with a tool scoped to the user.

**Under-the-Hood Mechanics**

- Filter inside the search, not after it: post-filtering top-k can leak through scores and returns too few results.
- Permissions change; index metadata must be updated or checked at query time.

**AI / Applied AI Production Mapping**

- Same rule as IDOR ([object-level authorization](../security-and-observability/security-and-trust-boundaries.md)). Include tenant and user scope in semantic-cache keys ([caching](../networking-and-delivery/caching-and-edge-delivery.md)).

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  U["① question"]
  SES["② identity from session"]
  F["③ filtered search"]
  L["④ model sees allowed docs only"]
  BAD["unfiltered store leaks"]
  U --> F
  SES --> F --> L
  U -.-> BAD
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class SES ctrl
  class U,F,L data
  class BAD err
```

**Production Config / Debugging**
```python
hits = index.search(vec, k=5, filter={"tenant_id": session.tenant, "owner_id": session.user})
# test: log in as A, ask for B's invoice id, expect zero hits and a 404 on the file link
```

**Staff-Level Trade-Offs and Pitfalls**

- A prompt instruction is not an access control.

## Quiz

1. Recall@20 is 0.95 but answers are often wrong. Where do you look?
2. A team wants to replace retrieval with a 1M-token prompt. How do you decide?
3. A user lost access to a project yesterday and the bot still quotes it. Why, and the fix?

??? success "Answer key (try the quiz first)"

    1. Ranking and generation: check NDCG and position, noise among the 20, then answer faithfulness. Raising recall further is not the bottleneck.
    2. Measure on your questions: accuracy, cost per query, latency and permission filtering. A 1M-token prompt also needs per-user filtering.
    3. ACL metadata or a cached answer is stale. Check permissions at query time or propagate revocations, and invalidate caches and history.
