# Context, Sampling and Scheduling

## Before you start

Basics: [language models](../foundations/language-models.md).

| Term | Plain meaning |
|---|---|
| Token | A piece of text the model counts in |
| Context window | How many tokens fit in one request, input and output together |
| Truncation | Silently cutting off what does not fit |
| Sampling | Choosing the next token from the probabilities |
| Temperature | How adventurous that choice is |
| Seed | A starting number that makes random choices repeatable |
| Job | Work that finishes, unlike a server that runs forever |
| Distributed training | One training run split across many GPUs that must all take part |
| Deadlock | Everyone holding something and waiting for someone else, so nothing moves |
| Gang scheduling | Start all of a job's pods together or none |
| Volcano | An add-on Kubernetes scheduler for batch jobs |


## Context window budget

- **Source:** [What Is a Context Window?](https://www.youtube.com/shorts/zkf1BMXvqF0)
- **Source Claims:** System instructions, history, the new message and the output share one hard limit. The Short lists sizes from 4,096 tokens (GPT-3.5) to 1 million (Gemini 1.5 Pro); those examples are older models, so check current limits.

### Start here

The model has no memory. Each request contains **everything** it should know, and all of it must fit in one window, measured in tokens (roughly three quarters of an English word).

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  subgraph W["One context window"]
    direction LR
    S["System instructions"] --- H["History"] --- N["New message"] --- O["Room for the answer"]
  end
```

| Strategy when it fills | Keeps | Loses |
|---|---|---|
| Drop oldest turns | Recent detail | Early decisions |
| Summarise old turns | Gist | Exact wording |
| Retrieve on demand | Precision | Anything search misses |

**Worked budget** (illustrative): an 8,000 token window with 1,000 for instructions and 1,500 reserved for the answer leaves 5,500 for history and documents. Count this in code before sending. Some servers cut silently instead of returning an error, so a forgotten instruction looks like a model fault.

### Going deeper

**Under-the-Hood Mechanics**

- Reserve output space. Attention and KV memory grow with length, and long contexts can lower recall of details.

**AI / Applied AI Production Mapping**

- Budget per source (system, retrieval, history, output), then trim or summarise history.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  B["① token budget"]
  SY["② system"]
  R["③ retrieved"]
  H["④ history"]
  O["⑤ reserved output"]
  X["over limit: error or truncation"]
  B --> SY --> R --> H --> O
  H -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class B ctrl
  class SY,R,H,O data
  class X err
```

**Production Config / Debugging**
```python
def fit(system, chunks, history, limit, out=1024):
    room = limit - out - n_tokens(system)
    while history and n_tokens(history) + n_tokens(chunks) > room:
        history.pop(0)          # oldest turn first
    assert n_tokens(chunks) <= room, "retrieval alone exceeds budget"
    return system, chunks, history
```

**Staff-Level Trade-Offs and Pitfalls**

- Dropping old turns breaks prompt-cache prefixes; compact in larger steps.

## Sampling settings

- **Source:** [6 LLM settings every AI Developer needs to know](https://www.youtube.com/shorts/tbNCwO6qQE0)
- **Source Claims:** Temperature controls randomness, top-p keeps the smallest set of tokens reaching a cumulative probability, top-k a fixed number, stop sequences end output, and frequency and presence penalties discourage repetition. Lock these down for constrained agents.

### Start here

The model outputs a probability for every possible next token. **Sampling** is how one gets picked.

Suppose the odds are: *Paris* 0.90, *Lyon* 0.05, *a* 0.03, everything else 0.02.

| Setting | Effect on that list |
|---|---|
| Temperature 0 | Always the top one |
| Temperature above 1 | Flattens odds, rare words appear more |
| top-k 2 | Only the best two are eligible |
| top-p 0.95 | Best ones until they total 0.95: Paris and Lyon |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  L["① model scores"] --> T["② divide by temperature"] --> F["③ filter with top-k or top-p"] --> P["④ pick one"] --> S["⑤ stop sequence reached?"]
  S -->|"no"| L
```

**By job.** Extraction and tool calls want low randomness. Brainstorming wants more. Penalties that discourage repeats can damage code and JSON, which repeat by nature.

### Going deeper

**Under-the-Hood Mechanics**

- Frequency penalty grows with how often a token appeared; presence penalty applies once it has appeared.
- Temperature 0 does not guarantee identical output on batched GPU serving.

**AI / Applied AI Production Mapping**

- Use low temperature and schema-constrained output for tool calls. Providers differ in which settings they accept.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  L["① logits"]
  P["② penalties"]
  T["③ temperature"]
  K1["④ top-k and top-p filter"]
  S["⑤ sample"]
  E["⑥ stop sequence check"]
  L --> P --> T --> K1 --> S --> E
  E -->|"continue"| L
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class P,T,K1 ctrl
  class L,S,E data
```

**Production Config / Debugging**
```json
{ "temperature": 0, "top_p": 1, "stop": ["\n\nCustomer:"], "max_tokens": 200 }
```

**Staff-Level Trade-Offs and Pitfalls**

- Penalties can corrupt code and JSON, where repetition is correct.

## Volcano: batch and gang scheduling

- **Source:** [Volcano - Advanced Batch Scheduling for Kubernetes](https://www.youtube.com/shorts/h7aZQjL4i_A)
- **Source Claims:** A Kubernetes batch scheduler with gang scheduling, queues with fair share, topology awareness, preemption and backfill. The Short cites up to 1,000 pods per second and up to 40% better utilisation; those are promotional figures I have not verified.

### Start here

The default scheduler places **one pod at a time**. Distributed training needs **all of its pods or none**.

Say the cluster has 8 GPUs and two jobs each need 6. Placing pod by pod can give each job 4. Neither can start, neither gives up, and all 8 GPUs sit reserved and idle.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  Q["① two jobs, 6 GPUs each, 8 free"]
  Q --> A["pod by pod: 4 and 4, both stuck"]
  Q --> B["gang: job A gets 6 and runs"]
  B --> C["job B waits in the queue"]
  B --> D["2 spare GPUs: backfill a small job"]
```

| Feature | Plain meaning |
|---|---|
| Gang | All or nothing |
| Fair-share queues | Teams get their portion, may borrow idle capacity |
| Topology aware | Put chatty pods on nearby hardware |
| Preemption | Higher priority can evict lower |
| Backfill | Small jobs fill gaps without delaying big ones |

Preemption only works well if jobs save checkpoints.

### Going deeper

**Under-the-Hood Mechanics**

- Gang scheduling places all pods of a group or none, preventing two jobs from each holding half the GPUs.

**AI / Applied AI Production Mapping**

- Distributed training and multi-node inference need it; single-pod serving usually does not. Kueue is an alternative that does admission queueing.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  J["① job: 8 GPU pods"]
  Q["② queue with share"]
  G["③ gang check: all 8 fit?"]
  B["④ bind all"]
  W["wait, backfill smaller jobs"]
  J --> Q --> G
  G -->|"yes"| B
  G -.->|"no"| W
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class Q,G ctrl
  class J,B data
  class W err
```

**Production Config / Debugging**
```yaml
apiVersion: batch.volcano.sh/v1alpha1
kind: Job
metadata: { name: train }
spec:
  schedulerName: volcano
  minAvailable: 8
  queue: ml
  tasks:
  - name: worker
    replicas: 8
    template:
      spec:
        restartPolicy: Never
        containers:
        - { name: t, image: registry.example.com/train:1, resources: { limits: { nvidia.com/gpu: 1 } } }
```

**Staff-Level Trade-Offs and Pitfalls**

- Backfill can starve large jobs; set priorities and reservations.

## Quiz

1. A long chat starts ignoring its system rules or erroring. What budget policy do you add?
2. A tool-calling agent emits invalid JSON now and then. Which settings and controls do you change?
3. Two 8-GPU jobs on a 12-GPU cluster are both stuck. Why, and what fixes it?

??? success "Answer key (try the quiz first)"

    1. Reserve output, cap retrieval, summarise old turns and keep system text pinned. Just buying a larger window raises cost and only delays it.
    2. Schema-constrained decoding, low temperature, no repetition penalties, validate and retry. Temperature alone does not guarantee valid JSON.
    3. Each holds part of its pods and waits for the rest. Gang scheduling admits a whole job or none.

## Hands-on lab

**Goal:** Overflow a context window, watch temperature change output, and see why gang scheduling matters.

**Needs:** Python 3.10+. The model experiments also need [Ollama](https://ollama.com) running with `ollama pull qwen2.5:3b` (about 1.9 GB). **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). 

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/context-sampling-and-scheduling.py`. Read it before running and predict the output.

```python
--8<-- "context-sampling-and-scheduling.py"
```

### 2. Run the experiments

#### Experiment 1

**Window large enough.**

```bash
python3 labs/context-sampling-and-scheduling.py context 8192
```

```text
num_ctx=8192: prompt tokens processed=1853, answer='PINEAPPLE'
```

#### Experiment 2

**Window too small.** Look at how many prompt tokens were processed, and what happened to the fact at the start.

```bash
python3 labs/context-sampling-and-scheduling.py context 512
```

```text
num_ctx=512: prompt tokens processed=258, answer='Mild'
```

#### Experiment 3

**Temperature 0.**

```bash
python3 labs/context-sampling-and-scheduling.py sample 0
```

```text
T=0.0 seed=1: Penguin
T=0.0 seed=2: Penguin
T=0.0 seed=3: Penguin
```

#### Experiment 4

**High temperature.** Output can differ by seed.

```bash
python3 labs/context-sampling-and-scheduling.py sample 1.5
```

```text
T=1.5 seed=1: Whale
T=1.5 seed=2: Panda
T=1.5 seed=3: Panda
```

#### Experiment 5

**Default scheduling.** Two jobs each hold part of what they need: deadlock.

```bash
python3 labs/context-sampling-and-scheduling.py gang default
```

```text
default: held={'jobA': 4, 'jobB': 4}, running=[], idle-but-held GPUs=8
```

#### Experiment 6

**Gang scheduling.** One runs, one waits.

```bash
python3 labs/context-sampling-and-scheduling.py gang volcano
```

```text
volcano: held={'jobA': 6, 'jobB': 0}, running=['jobA'], idle-but-held GPUs=0
```

### 3. Change it yourself

- Move the fact to the end of the prompt and rerun with 512.
- Add `top_p=0.1` with temperature 1.5.
- Add a third job needing 2 GPUs to `gang`. Should it jump the queue?

### 4. Explain it back

1. Did the server warn you that it truncated? How would you detect this in production?
2. Why is temperature 0 not a guarantee of identical output across hardware?
3. What does gang scheduling cost in utilisation?
