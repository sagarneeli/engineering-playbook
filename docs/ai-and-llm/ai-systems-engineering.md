# AI Systems Engineering

## Before you start

Basics: [language models](../foundations/language-models.md).

| Term | Plain meaning |
|---|---|
| Teacher and student | A large model and the small one trained to imitate it |
| Probability | How likely the model thinks each next word is |
| Loss | A score of how wrong a prediction is; training reduces it |
| Temperature (in training) | A dial that flattens probabilities so small ones are visible |
| Tool call | The model asking your program to run a function |
| Context | The text the model can currently see |
| Sandbox | A restricted place to run model-written code |
| Rust | A fast compiled programming language |
| Hot path | The code every single request passes through |
| Tokenization | Splitting text into tokens |
| Shadow traffic | Real requests copied to a new system whose answers are thrown away |
| Fingerprint or hash | A short code standing for some data, without storing the data |


## Model distillation: hard vs. soft targets

- **Source:** [What Is Model Distillation?](https://www.youtube.com/shorts/TYXNTeDen8k)
- **Source Claims:** A student trained only on text gets credit for one next word. A teacher returns probabilities over all words (soft targets), so the student learns near misses. After training the teacher is no longer needed. A 70B model at 2 bytes per parameter needs about 140 GB.

### Start here

A large model is accurate but expensive to serve. **Distillation** trains a small model (student) to imitate a large one (teacher).

The difference is in what the student is told. Ordinary training says "the next word was *cat*". The teacher says how likely every word was:

| Word | Hard target | Soft target |
|---|---|---|
| cat | 1 | 0.70 |
| kitten | 0 | 0.20 |
| dog | 0 | 0.09 |
| car | 0 | 0.01 |

The soft row teaches that *kitten* is nearly right and *car* is nonsense. That is far more information per example.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  X["① prompts from your task"] --> T["② teacher gives probabilities"]
  X --> S["③ student predicts"]
  T --> L["④ measure the gap"]
  S --> L
  L -->|"⑤ update student only"| S
  S --> E["⑥ evaluate, then ship without the teacher"]
```

**Temperature** divides the teacher's scores before turning them into probabilities, which flattens them so the small values carry more signal.

**Memory arithmetic.** Parameters times bytes each: 70 billion × 2 bytes = 140 GB, more than one 80 GB GPU. A 7B student needs 14 GB.

### Going deeper

**Under-the-Hood Mechanics**

- Loss typically mixes cross-entropy on the true token with KL divergence to the teacher distribution, often with a softmax temperature.
- Distillation changes architecture size; quantization ([Quantization](../ai-and-llm/compute-scheduling-and-model-placement.md)) changes precision. They compose.

**AI / Applied AI Production Mapping**

- Route easy traffic to a distilled model and escalate hard cases. Cost falls, but you now run a router and two eval suites.
- Check the teacher's license or terms before training on its outputs.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  T["① text"]
  TE["② teacher: probability per token"]
  ST["③ student prediction"]
  L["④ loss: hard plus soft"]
  EV["⑤ eval gate"]
  F["regresses on rare tasks"]
  T --> TE --> L
  T --> ST --> L
  L -->|"update weights"| ST
  ST --> EV
  EV -.-> F
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class L,EV ctrl
  class T,TE,ST data
  class F err
```

**Production Config / Debugging**
```python
import torch.nn.functional as F
def kd_loss(s, t, y, T=2.0, a=0.5):
    soft = F.kl_div(F.log_softmax(s/T, -1), F.softmax(t/T, -1), reduction="batchmean") * T*T
    return a*soft + (1-a)*F.cross_entropy(s, y)
```

**Staff-Level Trade-Offs and Pitfalls**

- The student inherits the teacher's mistakes and biases.
- Aggregate accuracy hides slice regressions.

## MCP and code mode

- **Source:** [MCP vs Code Mode: What Actually Changed?](https://www.youtube.com/shorts/hLmYtFZOGKc)
- **Source Claims:** Classic tool calling loads all tool descriptions and runs the model once per call (31 events means 31 turns). Code mode turns MCP tools into functions, has the model write one program that loops, and runs it in a network-isolated sandbox that can reach only the tools. Same server and permissions; the Short cites 81% fewer tokens in a Cloudflare demo, and a two-tool (search, execute) server for 2,500+ actions.

### Start here

With classic tool calling, **every result passes through the model**. To create 31 calendar events the model is run again after each one, rereading a history that keeps growing.

**Code mode** changes who does the looping. Tools appear as functions, the model writes a short program once, and a sandbox runs it.

| | One call per turn | Code mode |
|---|---|---|
| Model turns for 31 events | about 31 | 1 or 2 |
| Intermediate data | All enters context | Stays in the sandbox |
| Failure handling | Model reacts to each | Your code must handle it |
| Extra infrastructure | None | A safe sandbox |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  M["Model"] -->|"① writes one program"| S["Sandbox, no open network"]
  S -->|"② loop: call tool 31 times"| T["MCP server"]
  T -->|"③ results stay here"| S
  S -->|"④ short summary"| M
```

**Why tokens fall so much.** Cost of turn-by-turn grows roughly with the square of the number of steps, because each turn rereads all earlier results. A program pays for the code and the summary only.

**Two-tool servers** apply the same idea to discovery: instead of thousands of tool descriptions, offer *search* and *execute*.

### Going deeper

**Under-the-Hood Mechanics**

- Cost of turn-by-turn tool use grows with history resent on every turn; a program keeps intermediate results out of context.
- The program needs per-call authorization and audit, or one approval covers a loop of side effects.

**AI / Applied AI Production Mapping**

- This is model-generated code execution, so apply [sandbox isolation](../ai-and-llm/isolation-and-runtime.md).
- Put human approval and rate limits on the tool layer, not on the model turn.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant M as Model
  participant S as Sandbox
  participant T as MCP server
  M->>S: ① write program using tool functions
  loop 31 events
    S->>T: ② create event
    T-->>S: ③ result stays in sandbox
  end
  S-->>M: ④ short summary
  Note over S,T: failure path: partial loop, retry needs idempotency keys
```

**Production Config / Debugging**
```python
for i, m in enumerate(meetings):
    create_event(**m, idempotency_key=f"jan-{i}")   # assumes your tool accepts a key
print(f"created {len(meetings)}")
```

**Staff-Level Trade-Offs and Pitfalls**

- Fewer tokens, more execution risk and harder debugging; log every tool call.
- For one or two calls, direct tool use is simpler.

## Python to Rust on the API hot path, proven by shadow comparison

- **Source:** [Why Anthropic Switched From Python to Rust](https://www.youtube.com/shorts/sklpdYxZjdY)
- **Source Claims:** As reported by the Short (not independently verified): CPU work before the model (validation, prompt building, tokenization, safety checks) grew costly in Python; a Rust rewrite passed about 98% of tests but matched only about a quarter of real traffic at first; mismatches were recorded as privacy-preserving fingerprints and fixed with agent help plus engineer review; match rate reached 99.6%, CPU per request fell about 70% and replies started about 20% sooner.

### Start here

In an AI product, much time passes before the model produces anything: checking the request, assembling the prompt, counting tokens, running safety checks. That is ordinary CPU work, and it delays the first word.

Rewriting it in a faster language is easy to start and hard to prove correct. Tests cover what someone thought of. **Shadow comparison** covers what users actually send.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  R["① real request"] --> O["② old path answers the user"]
  R --> N["③ new path runs silently"]
  O --> C["④ compare"]
  N --> C
  C -->|"⑤ differ"| F["⑥ record a fingerprint, investigate"]
```

**Rules that keep it safe.** The new path must not write, charge or send anything. Normalise values that always differ, such as timestamps. Store hashes and field names, not user text.

| Stage | Traffic to new path | Gate to move on |
|---|---|---|
| Shadow | Copied, answers discarded | Match rate target |
| Canary | Small share served | Errors and latency |
| Full | All | Old path kept for rollback |

A passing test suite with a low live match rate, as in the story, means the tests did not describe the real behaviour.

### Going deeper

**Under-the-Hood Mechanics**

- Tests cover what you thought of; differential testing on live traffic covers what users do.
- Shadow traffic must not cause side effects, and nondeterminism (timestamps, IDs, ordering) has to be normalised before diffing.

**AI / Applied AI Production Mapping**

- Gateways around models are CPU bound: tokenisation and prompt assembly add to TTFT before any GPU work.
- Use the same shadow method when swapping inference engines or quantization levels.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  IN["① real request"]
  OLD["② old path: serves user"]
  NEW["③ new path: shadow, no side effects"]
  D["④ normalise and diff"]
  FP["⑤ fingerprint, no raw data"]
  FIX["⑥ fix, review, recheck"]
  IN --> OLD --> D
  IN -.->|"mirror"| NEW --> D
  D -->|"mismatch"| FP --> FIX
  FIX -.-> NEW
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class D,FIX ctrl
  class IN,OLD,NEW data
  class FP err
```

**Production Config / Debugging**
```yaml
# Envoy route mirroring: shadow responses are discarded
route:
  cluster: api-python
  request_mirror_policies:
  - cluster: api-rust-shadow
    runtime_fraction: { default_value: { numerator: 5 } }
```

**Staff-Level Trade-Offs and Pitfalls**

- Profile first: a few native extensions may beat a full rewrite.
- A mirrored LLM call doubles GPU cost; stub the model and compare the built prompt where possible.

## Quiz

1. Your distilled model matches the teacher on average but support tickets rise. What did the evaluation miss?
2. A code-mode agent failed halfway through 500 writes and was retried. What breaks and what should have been in place?
3. You are replacing a Python prompt-assembly service. Design the cutover and the rollback trigger.

??? success "Answer key (try the quiz first)"

    1. Slice evaluation: rare intents, languages and long context. Add them to the gate and route those slices to the larger model. A higher average score would not have shown it.
    2. The retry duplicates completed writes. Idempotency keys, a checkpoint of progress and bounded batch approval. Blind retry is the failure.
    3. Shadow, diff, fix until the match rate is stable, then canary by percentage with automatic rollback on mismatch, error rate or latency. A big-bang switch relying on unit tests is the runner-up and misses real inputs.

## Hands-on lab

**Goal:** See what soft targets carry, what code mode saves, and how shadow comparison catches a rewrite bug.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). 

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/ai-systems-engineering.py`. Read it before running and predict the output.

```python
--8<-- "ai-systems-engineering.py"
```

### 2. Run the experiments

#### Experiment 1

**Hard-ish targets.**

```bash
python3 labs/ai-systems-engineering.py distill 1
```

```text
T=1.0: cat=0.881  dog=0.119  car=0.000
```

#### Experiment 2

**Softened targets.** The student learns that dog is far closer to cat than car is.

```bash
python3 labs/ai-systems-engineering.py distill 4
```

```text
T=4.0: cat=0.574  dog=0.348  car=0.078
```

#### Experiment 3

**Every result goes through the model.**

```bash
python3 labs/ai-systems-engineering.py codemode direct
```

```text
direct: about 1289 tokens of results enter the model context
```

#### Experiment 4

**Code loops in a sandbox and returns a summary.**

```bash
python3 labs/ai-systems-engineering.py codemode code
```

```text
code: about 7 tokens of results enter the model context
```

#### Experiment 5

**Shadow comparison.** A rounding difference you would not see in a few unit tests.

```bash
python3 labs/ai-systems-engineering.py shadow
```

```text
500 of 1000 mirrored requests differ; first: input=7 old=8 new=7
```

### 3. Change it yourself

- Add a failure on event 17 and make the summary report it.
- Fix the rewrite and get zero differences.
- Log an input hash instead of raw values for mismatches.

### 4. Explain it back

1. Why raise temperature during distillation?
2. What must the sandbox restrict in code mode?
3. Why must the shadow path have no side effects?
