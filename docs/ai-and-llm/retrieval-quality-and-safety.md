# Retrieval Quality and Safety

## Before you start

Basics: [language models](../foundations/language-models.md). Read [Indexing](indexing.md) first for how search over documents works.

| Term | Plain meaning |
|---|---|
| Retrieval | Finding documents for a question |
| Relevant | A document that really helps answer it |
| Top k | The first k results, for example the top 5 |
| Ground truth | Questions with known correct documents, used for testing |
| Reranker | A slower, sharper second pass over results |
| Lost in the middle | Models overlooking facts buried mid-input |
| Citation | Pointing to the source of a claim |
| Tenant | One customer in a shared system |
| Session | The logged-in state that says who the user is |
| Pre-filter and post-filter | Removing forbidden documents before or after ranking |


## Retrieval metrics: recall@k, precision@k, MRR, NDCG

- **Source:** [RAG Retrieval Metrics Explained](https://www.youtube.com/shorts/1M24UHWL41A)
- **Source Claims:** Recall@k: how many of all relevant documents made the top results. Precision@k: how many of the top results are relevant. MRR: how high the first relevant one ranks. NDCG: whether relevant documents rank above irrelevant ones.

### Start here

If search returns the wrong documents, the best model cannot answer well. These metrics measure search **on its own**.

Say two documents are relevant (A and B) and search returns: **X, A, Y**.

| Metric | Question | Value here |
|---|---|---|
| Recall@3 | How many relevant ones did we find? | 1 of 2 = 0.50 |
| Precision@3 | How much of what we returned is useful? | 1 of 3 = 0.33 |
| MRR | How high is the first relevant one? | rank 2 = 0.50 |
| NDCG | Are relevant ones near the top? | Below 1, A sits under X |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  G["① questions with known answers"] --> S["② run search"] --> M["③ compute metrics"] --> D{"④ worse than last release?"}
  D -->|"yes"| B["block the change"]
  D -->|"no"| OK["ship"]
```

Start with 30 to 50 real questions from users and add every failure you find. Recall matters most before a reranker, precision after it.

### Going deeper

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

### Start here

It is tempting to paste everything into a large window. Models tend to use the start and end of a long input better than the middle, and extra text also costs money and time and may contradict itself.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  Q["① question"] --> R["② search: top 20"] --> RR["③ rerank: keep best 3"] --> O["④ place in prompt, clearly labelled"] --> M["⑤ answer with citations"]
```

| Approach | Input tokens (the video's example) | Risk |
|---|---|---|
| Everything | 30,000 | Buried or conflicting facts |
| Retrieved pages | 500 | Search misses the page |

At 60 times fewer tokens, the same budget serves far more questions. The new risk moves to search, which is why the metrics above matter. Long context still suits tasks that need the whole document, such as summarising one contract.

### Going deeper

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

### Start here

The model repeats whatever it is given. If another customer's invoice reaches the prompt, no instruction reliably stops it from being shown. **Permission must be applied before search results exist.**

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant U as Customer 7
  participant A as App
  participant S as Search index
  participant M as Model
  U->>A: ① show my last invoice
  A->>A: ② read customer_id from login session
  A->>S: ③ search where customer_id = 7
  S-->>A: ④ only their documents
  A->>M: ⑤ question plus allowed documents
  M-->>U: ⑥ answer
```

| Where you filter | Safe? |
|---|---|
| Ask the model to ignore others | No |
| Filter after ranking | Risky, can also return nothing |
| Filter inside the query | Yes |
| Separate index per tenant | Strongest, more to operate |

Also check the other routes to the same data: cached answers, chat history and download links. A search that works for one user in testing proves nothing about two.

### Going deeper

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

## Hands-on lab

**Goal:** Compute retrieval metrics, filter by permission before ranking, and test whether extra context hurts.

**Needs:** Python 3.10+. The model experiments also need [Ollama](https://ollama.com) running with `ollama pull qwen2.5:3b` (about 1.9 GB). **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). 

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/retrieval-quality-and-safety.py`. Read it before running and predict the output.

```python
--8<-- "retrieval-quality-and-safety.py"
```

### 2. Run the experiments

#### Experiment 1

**Both relevant documents on top.**

```bash
python3 labs/retrieval-quality-and-safety.py metrics d1,d4,d2,d3
```

```text
d1,d4,d2,d3: recall@3=1.00 precision@3=0.67 MRR=1.00 NDCG@3=1.00
```

#### Experiment 2

**Same documents, worse order.** Which metrics notice?

```bash
python3 labs/retrieval-quality-and-safety.py metrics d2,d3,d1,d4
```

```text
d2,d3,d1,d4: recall@3=0.50 precision@3=0.33 MRR=0.33 NDCG@3=0.31
```

#### Experiment 3

**Filter after ranking.** The user gets nothing although a permitted document exists.

```bash
python3 labs/retrieval-quality-and-safety.py acl postfilter
```

```text
postfilter: eng user gets nothing
```

#### Experiment 4

**Filter before ranking.**

```bash
python3 labs/retrieval-quality-and-safety.py acl prefilter
```

```text
prefilter: eng user gets ['salary bands public']
```

#### Experiment 5

**Little context.**

```bash
python3 labs/retrieval-quality-and-safety.py haystack 5
```

```text
5 distractors, 150 prompt tokens: 7391  (correct: 7391)
```

#### Experiment 6

**Much more context.** A small local model may or may not still find it; record what yours does and how long it takes.

```bash
python3 labs/retrieval-quality-and-safety.py haystack 400
```

```text
400 distractors, 8640 prompt tokens: 7391  (correct: 7391)
```

### 3. Change it yourself

- Add a third relevant document and recompute recall@3.
- Try `haystack` at 50, 200, 800 and move the key line to the start.
- Add a tenant ID to the ACL filter.

### 4. Explain it back

1. Which metric fits a single-answer lookup, and which a research task?
2. Why is post-filtering also a leak risk through counts and timing?
3. Why is a longer context not automatically better?
