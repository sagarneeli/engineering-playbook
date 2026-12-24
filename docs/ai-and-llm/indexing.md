# Indexing

## Chunking: fixed-size vs semantic

- **Source:** [RAG Chunking Strategies Explained](https://www.youtube.com/shorts/vvp97qJB6CU)
- **Source Claims:** Fixed-size chunking cuts by characters, words, tokens, sentences or paragraphs and ignores topic boundaries. Semantic chunking splits where similarity between neighbouring sentences drops, which keeps topics together at extra engineering cost. (The Short calls tokens "an embedding representation"; they are not. Tokens are text units, embeddings are vectors.)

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
