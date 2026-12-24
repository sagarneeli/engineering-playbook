# Indexing

## Before you start

Basics: [language models](../foundations/language-models.md).

**The big picture (RAG):** a model does not know your documents. So you prepare them for search, and paste the relevant parts into the prompt. *Indexing* is the preparation step.

| Term | Plain meaning |
|---|---|
| Corpus | All your documents |
| Chunk | One piece of a document |
| Ingestion | Reading, cutting and storing documents |
| Embedding model | A model that turns text into numbers capturing meaning |
| Vector | That list of numbers |
| Dimension | How many numbers are in the list |
| Similarity (cosine) | How closely two vectors point the same way |
| Vector database or index | Storage that finds the closest vectors quickly |
| float32 | A 4-byte number |


## Chunking: fixed-size vs semantic

- **Source:** [RAG Chunking Strategies Explained](https://www.youtube.com/shorts/vvp97qJB6CU)
- **Source Claims:** Fixed-size chunking cuts by characters, words, tokens, sentences or paragraphs and ignores topic boundaries. Semantic chunking splits where similarity between neighbouring sentences drops, which keeps topics together at extra engineering cost. (The Short calls tokens "an embedding representation"; they are not. Tokens are text units, embeddings are vectors.)

### Start here

Documents are too long to search as single items or to paste into a prompt, so they are cut into **chunks**. Search returns chunks, so a bad cut means a bad answer.

Take: "Create the new key. Deploy it. | Revoke the old key last." If the cut falls at the bar, a search about rotating keys may return the first half and miss the most important step.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  D["① document"] --> F["fixed: cut every N characters"]
  D --> S["semantic: cut where the topic changes"]
  F --> C["② chunks"]
  S --> C
  C --> E["③ embed each chunk"] --> I["④ index"]
```

| Method | Cost | Weakness |
|---|---|---|
| Fixed size | Trivial | Splits ideas |
| Fixed with overlap | Slightly more storage | Duplicated results |
| By headings or paragraphs | Low | Uneven sizes |
| Semantic | Embedding calls at ingest | Threshold needs tuning |

Small chunks match precisely but lack context; large chunks have context but blur the match. A common middle path is to search small pieces and hand the model the surrounding section.

### Going deeper

**Under-the-Hood Mechanics**

- Embedding models have an input token limit, and text beyond it may be truncated or rejected.
- One vector summarises a whole chunk, so large chunks blur topics and small ones lose context. Overlap and parent-document retrieval recover context.
- Semantic chunking needs an embedding pass per sentence and a threshold to tune.

**AI / Applied AI Production Mapping**

- Start with structure-aware splitting (headings, code blocks, tables), then measure. Version chunker settings with the index, since a change means re-indexing.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  D["① document"]
  S["② split by structure"]
  SIM["③ compare neighbour sentences"]
  C1["④ chunk with metadata and ACL"]
  E["⑤ embed"]
  I["⑥ index"]
  X["cut mid-idea: answer split in two"]
  D --> S --> SIM --> C1 --> E --> I
  S -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class SIM ctrl
  class D,S,C1,E,I data
  class X err
```

**Production Config / Debugging**
```python
def chunks(sentences, vecs, max_tokens=400, drop=0.6):
    cur = [sentences[0]]
    for prev, v, s in zip(vecs, vecs[1:], sentences[1:]):
        if cosine(prev, v) < drop or n_tokens(cur + [s]) > max_tokens:
            yield " ".join(cur); cur = []
        cur.append(s)
    yield " ".join(cur)
```

**Staff-Level Trade-Offs and Pitfalls**

- Better chunking is only real if retrieval metrics on your own questions improve.

## Embeddings and dimensionality

- **Source:** [What is an Embedding Model?](https://www.youtube.com/shorts/KTc0qvJEqhY)
- **Source Claims:** An embedding model turns text into a vector so that similar meanings ("holiday", "vacation") sit close, and search compares meaning instead of exact words. The Short gives 1,536 as a typical dimension; that is one common size, and models vary.

### Start here

Keyword search fails when the question says "holiday" and the policy says "vacation". An **embedding** turns text into a list of numbers so that similar meanings land near each other.

Picture only two numbers per text, as points on a map (illustrative):

| Text | x | y |
|---|---|---|
| holiday allowance | 0.90 | 0.10 |
| vacation days | 0.88 | 0.14 |
| server restart | 0.05 | 0.95 |

The first two point the same way. **Cosine similarity** measures that angle.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  Q["① question"] --> E["② same embedding model"] --> V["③ vector"]
  V --> N["④ nearest neighbours in the index"] --> R["⑤ top chunks"]
```

**Cost of size.** Bytes = vectors × dimensions × 4. Ten million at 1,536 dimensions is about 61 GB before index overhead. **One rule:** vectors from different models cannot be compared, so changing model means re-embedding everything.

### Going deeper

**Under-the-Hood Mechanics**

- Cosine similarity or dot product over approximate nearest-neighbour indexes. Memory is about vectors x dimensions x 4 bytes, plus index overhead.
- Queries and documents must use the same model. Negation and exact identifiers are weak spots.

**AI / Applied AI Production Mapping**

- Combine with keyword search (BM25) for error codes and names. Quantized or truncated vectors trade recall for memory.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  T["① text"]
  M["② embedding model"]
  V["③ vector"]
  ANN["④ nearest neighbour search"]
  R["⑤ top results"]
  X["model changed: old vectors incompatible"]
  T --> M --> V --> ANN --> R
  M -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class M ctrl
  class T,V,ANN,R data
  class X err
```

**Production Config / Debugging**
```python
print(10_000_000 * 1536 * 4 / 1e9, "GB of raw vectors")   # 61 GB before index overhead
```

**Staff-Level Trade-Offs and Pitfalls**

- A model upgrade is a full re-embed and a dual-index cutover ([Kafka replay](../data-and-distributed-systems/messaging-and-event-backbones.md)).

## Quiz

1. Answers about a procedure are consistently missing its last steps. What in indexing do you check?
2. Users search an error code and get unrelated documents. Why, and what do you add?
3. You must upgrade the embedding model with no downtime. Outline it.

??? success "Answer key (try the quiz first)"

    1. Chunk boundaries and token limits: the procedure was split or truncated. Split by structure and retrieve the parent section. A bigger k alone may still miss the orphaned tail.
    2. Embeddings blur exact identifiers. Add hybrid keyword search and metadata filters. A larger embedding dimension does not guarantee exact match.
    3. Build a second index with the new model, dual-write, backfill, compare metrics, switch queries, then retire the old one. Mixing vectors in one index breaks ranking.

## Hands-on lab

**Goal:** Compare chunking strategies and see what vector dimensions cost.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). 

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/indexing.py`. Read it before running and predict the output.

```python
--8<-- "indexing.py"
```

### 2. Run the experiments

#### Experiment 1

**Fixed-size chunks.** Read the returned chunk: is the instruction complete?

```bash
python3 labs/indexing.py fixed 256
```

```text
fixed, 256 dims: top chunk (0.47): 'evoke the old key last. Database failover. Promote the repli'
  storage for 10M chunks: 10.24 GB as float32
```

#### Experiment 2

**Chunks split on headings.**

```bash
python3 labs/indexing.py semantic 256
```

```text
semantic, 256 dims: top chunk (0.58): 'Rotating keys. Create the new key. Deploy it. Revoke the old key last. '
  storage for 10M chunks: 10.24 GB as float32
```

#### Experiment 3

**Too few dimensions.** Unrelated words collide and scores blur.

```bash
python3 labs/indexing.py semantic 8
```

```text
semantic, 8 dims: top chunk (0.91): 'Rotating keys. Create the new key. Deploy it. Revoke the old key last. '
  storage for 10M chunks: 0.32 GB as float32
```

#### Experiment 4

**Very wide vectors.** Storage grows linearly.

```bash
python3 labs/indexing.py semantic 3072
```

```text
semantic, 3072 dims: top chunk (0.58): 'Rotating keys. Create the new key. Deploy it. Revoke the old key last. '
  storage for 10M chunks: 122.88 GB as float32
```

### 3. Change it yourself

- Add 10-character overlap to fixed chunking.
- Ask "how do I swap credentials". This toy embedding matches words only; what would a real embedding model do?
- With Ollama, run `ollama pull nomic-embed-text` and replace `embed` with a call to `/api/embed`.

### 4. Explain it back

1. Why does chunk size trade precision against context?
2. What must you do when you change embedding model?
3. When would keyword search beat vectors?
