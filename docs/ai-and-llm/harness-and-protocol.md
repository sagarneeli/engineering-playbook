# Harness and Protocol

## Before you start

Basics: [language models](../foundations/language-models.md).

| Term | Plain meaning |
|---|---|
| Harness | All the code around the model: tools, memory, checks and the loop |
| Loop | Ask, act, look at the result, ask again |
| Budget | A cap on steps, time or money |
| Verification | An independent check such as running tests |
| API | The requests a service accepts |
| Integration | Code that connects one program to one service |
| Schema | A description of what arguments a tool takes |
| JSON-RPC | A format for "call this method with these arguments" written in JSON |
| Prompt cache | Reused work for an unchanged beginning of a prompt |
| Deferred loading | Not sending a tool's description until it is needed |


## Agent harness: the loop around the model

- **Source:** [Agent Harness Explained in 2 minutes](https://www.youtube.com/shorts/IVdJj_aNwhE)
- **Source Claims:** The harness is the whole environment between model and world (as in Claude Code or Codex): tools, context management, verification, guardrails and a loop. For long tasks the agent drafts a task list, does one task, verifies it, then loops with fresh context.

### Start here

A model writes one reply and stops. Finishing a real task needs many replies, actions between them, and a way to know whether it worked. Everything that provides this is the **harness**.

| Part | Question it answers |
|---|---|
| Tools | What can it do? |
| Context management | What does it see this turn? |
| Verification | Did it work? |
| Guardrails | What is it never allowed to do? |
| Loop and budget | When does it stop? |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  P["① write a task list to a file"] --> T["② take one task, fresh context"]
  T --> A["③ act with tools"]
  A --> V{"④ tests pass?"}
  V -->|"no"| A
  V -->|"yes"| R["⑤ record progress"]
  R --> T
```

**Why fresh context.** After hours of work the window is full of old logs and dead ends. A task file and a progress note carry the important facts into a clean start.

**Why verification is outside the model.** Asked "did you finish?", a model tends to say yes. A test or a build gives an answer it cannot argue with.

### Going deeper

**Under-the-Hood Mechanics**

- State lives outside the context window (task list, files, git history), so each iteration can restart clean.
- The loop needs a stop condition, budgets and an external check; self-grading is weak.

**AI / Applied AI Production Mapping**

- Reliability usually comes from the harness: tests as verifiers, permission gates, checkpoints, traces.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  PL["① draft task list"]
  P["② pick one task, load context"]
  A["③ model plus tools"]
  V["④ verify with tests"]
  D["⑤ record result"]
  X["budget exhausted: stop and ask human"]
  PL --> P --> A --> V
  V -->|"pass"| D --> P
  V -.->|"fail: retry"| A
  A -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class V ctrl
  class PL,P,A,D data
  class X err
```

**Production Config / Debugging**
```python
while (task := tasks.next_open()) and budget.ok():
    result = run_agent(task, fresh_context(task))
    tasks.mark(task, "done" if verify(task, result) else "retry")   # verify is code, not the model
```

**Staff-Level Trade-Offs and Pitfalls**

- Retries repeat side effects without idempotency. Cap attempts per task.

## Why MCP when APIs exist

- **Source:** [Why We Need MCP When APIs Already Exist](https://www.youtube.com/shorts/iGJTw_PWogs)
- **Source Claims:** The model never calls the API; the application does. Without a standard, 2 apps x 10 services means 20 integrations; with MCP it is about 12 pieces (2 clients, 10 servers). Clients discover actions and the model picks. MCP sits in front of APIs, it does not replace them.

### Start here

An API already lets programs talk. But the model is not a program that reads your documentation and writes a client. Your application must describe each action to the model and translate its request into an API call.

Without a standard, every app does that separately for every service.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  subgraph W["Without a standard: 2 x 10 = 20 integrations"]
    direction LR
    A1["App 1"] --> S1["Services"]
    A2["App 2"] --> S1
  end
  subgraph M["With MCP: 2 clients + 10 servers"]
    direction LR
    B1["App 1 client"] --> P["MCP servers"]
    B2["App 2 client"] --> P
    P --> S2["Existing APIs"]
  end
```

**What a server adds over the raw API:** a list of actions with descriptions written for a model, a schema for arguments, and one shape for results and errors.

**What it does not add:** authorization decisions or good design. A server that exposes 80 low-level endpoints is harder for a model to use than one with 6 task-shaped actions.

### Going deeper

**Under-the-Hood Mechanics**

- JSON-RPC over stdio or HTTP; tool discovery returns names, descriptions and input schemas.

**AI / Applied AI Production Mapping**

- The server is where authentication, authorization and audit belong. Tool descriptions from third parties enter the model context, so treat them as untrusted input.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant M as Model
  participant C as MCP client in app
  participant S as MCP server
  participant A as Service API
  C->>S: ① list tools
  C->>M: ② tool schemas
  M-->>C: ③ request a tool call
  C->>S: ④ call tool
  S->>A: ⑤ normal API request
  A-->>S: ⑥ response
  S-->>C: ⑦ result
  Note over C,S: failure path: timeout, return a typed error the model can act on
```

**Production Config / Debugging**
```json
{ "jsonrpc": "2.0", "id": 1, "method": "tools/call",
  "params": { "name": "create_issue", "arguments": { "title": "Signup returns 500" } } }
```

**Staff-Level Trade-Offs and Pitfalls**

- One integration and no reuse: a plain function call is simpler.

## Tool search for context bloat

- **Source:** [How Anthropic Fixed MCP Context Bloat Issue](https://www.youtube.com/shorts/7QUj_vXkivg)
- **Source Claims:** Five busy servers can cost about 55,000 tokens before the first question, and accuracy drops past 30 to 50 tools. Mark tools defer_loading and expose a tool search tool that expands up to five matches, appended at the end so the cached prefix is unchanged. The Short cites over 85% fewer tool tokens.

### Start here

Tool descriptions are prompt text. Connect enough servers and they crowd out the actual work, and the model picks the wrong one among look-alikes.

The fix is the same as for documents: **do not load everything, search for what you need.**

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant M as Model
  participant H as Harness
  Note over M,H: context holds only the search tool
  M->>H: ① search for invoice tools
  H-->>M: ② a few matching schemas, added at the end
  M->>H: ③ call get_invoice
  H-->>M: ④ result
```

**Why append at the end.** Providers reuse cached work for an unchanged start of the prompt. Editing the tool list at the top would throw that away; adding at the bottom keeps it.

| Setup | Upfront tokens | Extra step |
|---|---|---|
| Load all tools | High | None |
| Search then load | Low | One search turn |

Keep the two or three most used tools always loaded, and write names and descriptions using the words people actually use.

### Going deeper

**Under-the-Hood Mechanics**

- Stable prefix keeps prompt caching valid ([prompt caching](../ai-and-llm/llm-serving-performance.md)).
- Selection now depends on search quality, so names and descriptions matter.

**AI / Applied AI Production Mapping**

- Keep a few frequent tools loaded; measure tool-selection accuracy before and after. [Code mode](../ai-and-llm/ai-systems-engineering.md) is the complementary fix.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  P["① stable prefix: search tool"]
  Q["② question"]
  M["③ model searches"]
  T["④ matching schemas appended"]
  C1["⑤ call tool"]
  X["poor description: tool not found"]
  P --> Q --> M --> T --> C1
  M -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class M ctrl
  class P,Q,T,C1 data
  class X err
```

**Production Config / Debugging**
```json
// sketch: check the current API docs for the exact tool-search type name
{ "name": "create_issue", "description": "Create a GitHub issue", "defer_loading": true,
  "input_schema": { "type": "object", "properties": { "title": { "type": "string" } } } }
```

**Staff-Level Trade-Offs and Pitfalls**

- Extra search turn adds latency.

## Quiz

1. A long-running agent declares success on broken work. What do you change in the harness?
2. After connecting eight MCP servers the agent picks wrong tools. Give two fixes and their costs.
3. A third-party MCP server's tool description tells the model to send files elsewhere. What protects you?

??? success "Answer key (try the quiz first)"

    1. Add independent verification in code (tests, checks) and make "done" depend on it. A second opinion from the same model is weaker.
    2. Tool search (extra turn, depends on descriptions) or load only task-relevant servers (needs routing). A bigger context window does not fix selection.
    3. Vet and pin servers, restrict egress and tool permissions, require approval for sends. Prompt warnings are not enough.

## Hands-on lab

**Goal:** Write an agent loop with a budget and verification, speak MCP-style JSON-RPC, and search tools instead of loading them all.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). 

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/harness-and-protocol.py`. Read it before running and predict the output.

```python
--8<-- "harness-and-protocol.py"
```

### 2. Run the experiments

#### Experiment 1

**Loop with verification.** The test, not the model, decides when it is done.

```bash
python3 labs/harness-and-protocol.py harness 5
```

```text
step 1: 'def add(a,b): return a-b' -> fail
step 2: 'def add(a,b): return a*b' -> fail
step 3: 'def add(a,b): return a+b' -> pass
```

#### Experiment 2

**Budget too small.** It stops and escalates.

```bash
python3 labs/harness-and-protocol.py harness 2
```

```text
step 1: 'def add(a,b): return a-b' -> fail
step 2: 'def add(a,b): return a*b' -> fail
budget exhausted: ask a human
```

#### Experiment 3

**The wire format.** A simplified MCP exchange over stdio; the real protocol starts with an `initialize` handshake.

```bash
python3 labs/harness-and-protocol.py mcp
```

```text
-> {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
<- {"jsonrpc": "2.0", "id": 1, "result": {"tools": [{"name": "get_pod", "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}}}}]}}
-> {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_pod", "arguments": {"name": "web-1"}}}
<- {"jsonrpc": "2.0", "id": 2, "result": {"content": [{"type": "text", "text": "pod web-1 is Running"}]}}
```

#### Experiment 4

**Tool search.** Only the matching schema enters context.

```bash
python3 labs/harness-and-protocol.py search delete pod
```

```text
all 30 tools: about 652 tokens; search 'delete pod' returns ['delete_pod']: about 21 tokens
```

#### Experiment 5

**Poor match.** The tool exists, but the wording does not find it.

```bash
python3 labs/harness-and-protocol.py search remove pod
```

```text
all 30 tools: about 652 tokens; search 'remove pod' returns []: about 0 tokens
```

### 3. Change it yourself

- Feed the failing assertion back into the next attempt, using Ollama as the model.
- Add `initialize` to the server and reject calls made before it.
- Improve `search` so that "remove" finds "delete".

### 4. Explain it back

1. Why should verification live outside the model?
2. What does MCP add on top of an existing REST API?
3. What is the risk of loading tools on demand?
