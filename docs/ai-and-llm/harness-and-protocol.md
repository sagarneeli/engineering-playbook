# Harness and Protocol

## Agent harness: the loop around the model

- **Source:** [Agent Harness Explained in 2 minutes](https://www.youtube.com/shorts/IVdJj_aNwhE)
- **Source Claims:** The harness is the whole environment between model and world (as in Claude Code or Codex): tools, context management, verification, guardrails and a loop. For long tasks the agent drafts a task list, does one task, verifies it, then loops with fresh context.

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
