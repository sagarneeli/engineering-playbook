# Agent Tooling

## Running MCP servers: local stdio vs remote HTTP

- **Source:** [How Do You Actually Use an MCP Server?](https://www.youtube.com/shorts/9wseviktBwI)
- **Source Claims:** "claude mcp add playwright -- npx @playwright/mcp" starts a local process speaking over stdio that drives a local browser; the client discovers tools; the page is returned as a text snapshot with element references. GitHub's server is remote over HTTP with a personal access token that bounds what the agent can reach.

**Under-the-Hood Mechanics**

- Tool discovery adds descriptions to model context. A local server runs with your user's privileges; a remote one holds a credential on your behalf.

**AI / Applied AI Production Mapping**

- Combining a tool that reads untrusted pages with a tool that writes to repositories is a prompt-injection path. Use narrow tokens and approval on writes, and pin server versions.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant C as Agent client
  participant P as Local MCP over stdio
  participant B as Browser
  participant G as Remote MCP over HTTP
  C->>P: ① list tools
  C->>P: ② navigate
  P->>B: ③ drive page
  B-->>C: ④ text snapshot, untrusted content
  C->>G: ⑤ create issue with scoped token
  Note over C,G: risk: page text steering a write call
```

**Production Config / Debugging**
```bash
claude mcp add playwright -- npx @playwright/mcp@<pinned-version>
claude mcp list
# GitHub: use a fine-grained token limited to one repo with Issues write only
```

**Staff-Level Trade-Offs and Pitfalls**

- Unpinned npx runs whatever was published last.
- Never put tokens in shell history or a committed config.

## Quiz

1. Your CI agent has browser and GitHub tools. Design the trust boundaries.
2. Context cost tripled after adding four MCP servers. What do you do?
3. A tool server update changed behaviour overnight. What was missing?

??? success "Answer key (try the quiz first)"

    1. Sandbox the browser with no secrets, scoped token, approval for writes, treat page text as data. Prompt instructions are the weak runner-up.
    2. Load fewer servers per task, or use tool search or [code mode](../ai-and-llm/ai-systems-engineering.md). Caching reduces price but not context pressure.
    3. Version pinning and review of upgrades.
