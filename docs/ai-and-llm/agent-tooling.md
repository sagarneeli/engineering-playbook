# Agent Tooling

## Before you start

Basics: [language models](../foundations/language-models.md).

A model only produces text. A **tool** is a function your program runs when the model asks for it, such as "open this page".

| Term | Plain meaning |
|---|---|
| MCP | Model Context Protocol, an agreed format for offering tools |
| MCP server | A program that offers tools |
| MCP client | The part of your agent app that calls them |
| stdio | A program's standard input and output: text piped in and out, no network |
| HTTP | The request and response protocol of the web |
| npx | A command that downloads and runs a JavaScript package |
| Personal access token | A password-like string with limited permissions |
| Scope | What a token is allowed to do |
| Text snapshot | A written description of a web page's buttons and fields |


## Running MCP servers: local stdio vs remote HTTP

- **Source:** [How Do You Actually Use an MCP Server?](https://www.youtube.com/shorts/9wseviktBwI)
- **Source Claims:** "claude mcp add playwright -- npx @playwright/mcp" starts a local process speaking over stdio that drives a local browser; the client discovers tools; the page is returned as a text snapshot with element references. GitHub's server is remote over HTTP with a personal access token that bounds what the agent can reach.

### Start here

A model can only produce text. To open a web page or read a pull request, some program must do it on the model's behalf. An **MCP server** is that program. It publishes a list of actions, and your agent app (the client) calls them when the model asks.

The first decision is **where that program runs**.

| Question | Local (stdio) | Remote (HTTP) |
|---|---|---|
| Who starts it | Your client, as a child process | Already running somewhere |
| How they talk | Lines of JSON on stdin and stdout | HTTP requests |
| Identity | Whatever your user account can do | A token or OAuth grant |
| Good for | Your browser, files, local repo | Shared SaaS such as GitHub |
| Main risk | It is code running as you | A token with too much scope |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  C["Agent app: MCP client"]
  C -->|"① start process, write to stdin"| L["Local server: Playwright"]
  L -->|"② drives"| B["Browser on your machine"]
  C -->|"③ HTTPS with token"| R["Remote server: GitHub"]
  R -->|"④ allowed only what the token allows"| G["Your repositories"]
```

**What happens with the browser example.** You run the add command once. On the next session the client starts the server, asks it for its tools, and passes their descriptions to the model. The model picks "open page". The server opens it and returns a **text snapshot**: each button and field has a reference such as `ref=e12`. The model then says "click e12". It works from structured text, not pixels, which is cheaper and more precise.

**Worked example on scope.** A token that can read one repository limits an injected instruction to reading that repository. A token with write access to the whole organisation turns the same injection into a serious incident.

### Going deeper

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

## Hands-on lab

**Goal:** Run one tool server two ways, local stdio and remote HTTP, and compare the trust boundary.

**Needs:** Python 3.10+, nothing to install. **Time:** about 30 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). 

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/agent-tooling.py`. Read it before running and predict the output.

```python
--8<-- "agent-tooling.py"
```

### 2. Run the experiments

#### Experiment 1

**Local stdio server.** It is your process: it inherits your environment, secrets included.

```bash
python3 labs/agent-tooling.py stdio
```

```text
stdio child sees: {"user": "you", "can_read_secret": true}
```

#### Experiment 2

**Remote server with a valid token.** It sees only what the request carries.

```bash
python3 labs/agent-tooling.py http lab-token
```

```text
http server answers: {"user": "from-token", "can_read_secret": false}
```

#### Experiment 3

**Bad token.**

```bash
python3 labs/agent-tooling.py http wrong
```

```text
http server answers: 401 Unauthorized
```

### 3. Change it yourself

- Pass a minimal `env` to the stdio child and confirm the secret disappears.
- Give tokens scopes and reject a write with a read-only token.
- Add a request timeout and decide what the model should be told.

### 4. Explain it back

1. Why is installing a stdio server like running any other program?
2. What does a remote server need that a local one does not?
3. Where should the user identity come from?
