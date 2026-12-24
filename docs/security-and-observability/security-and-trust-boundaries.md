# Security and Trust Boundaries

## IDOR and object-level authorization

- **Source:** [What Is IDOR?](https://www.youtube.com/shorts/2EMzcPWrfcg)
- **Source Claims:** Changing invoice 1042 to 1043 returns another customer's data because the server authenticates but does not authorize. Fix by checking ownership in the query and returning 404. Random IDs only make guessing harder.

**Under-the-Hood Mechanics**

- Enforce in the data layer (tenant predicate or row-level security), not per handler. Writes need the same check as reads.

**AI / Applied AI Production Mapping**

- RAG is IDOR at scale: retrieval must filter by the caller's permissions before context reaches the model. Agent tool arguments are attacker-influenced IDs.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  U["① request invoice 1043"]
  A["② authenticate: who"]
  Z["③ authorize: id AND owner"]
  OK["row returned"]
  NO["404"]
  U --> A --> Z
  Z --> OK
  Z -.-> NO
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class A,Z ctrl
  class U,OK data
  class NO err
```

**Production Config / Debugging**
```sql
SELECT * FROM invoices WHERE id = $1 AND owner_id = $2;
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
CREATE POLICY owner ON invoices USING (owner_id = current_setting('app.user_id')::bigint);
-- table owners bypass RLS unless FORCE ROW LEVEL SECURITY is set
```

**Staff-Level Trade-Offs and Pitfalls**

- With connection pools, set the session variable per transaction (SET LOCAL) or it leaks between users.

## OTP expiry: TOTP vs stored codes

- **Source:** [How OTPs Expire Exactly on Time](https://www.youtube.com/shorts/yvYncvQVQcg)
- **Source Claims:** TOTP: both sides hold a secret and HMAC the 30-second time step; the server computes only on submit, rejects reused steps and often accepts the previous window. SMS or email codes are random, stored in Redis with a 2-minute TTL and deleted on success.

**Under-the-Hood Mechanics**

- Expiry is a property of the computation (TOTP) or of the store (TTL). Consume atomically, and limit attempts: six digits is brute-forceable.

**AI / Applied AI Production Mapping**

- Short-lived signed or stored tokens for agent actions and human approvals follow the same rule: expiring, single-use, bound to the action.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  G["① generate and SET with TTL"]
  S["② send code"]
  V["③ verify: atomic compare and delete"]
  OK["accepted once"]
  NO["expired, reused or too many tries"]
  G --> S --> V --> OK
  V -.-> NO
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class G,V ctrl
  class S,OK data
  class NO err
```

**Production Config / Debugging**
```bash
redis-cli SET otp:42 493018 EX 120 NX
redis-cli INCR otp:42:tries && redis-cli EXPIRE otp:42:tries 120
# compare-and-delete in one Lua script so two requests cannot both succeed
```

**Staff-Level Trade-Offs and Pitfalls**

- Clock skew breaks TOTP; a wider window trades security for usability. SMS is weaker than app or passkey.

## Alpine SSH password bypass, as reported

- **Source:** [How a Long Password Broke SSH on Alpine Linux](https://www.youtube.com/shorts/0wKkxR-n2ok)
- **Source Claims:** As reported by the Short (I have not verified it against an advisory): on Alpine, passwords of 257 to 1024 characters can log into accounts whose shadow entry is "*", because musl crypt returns "*" on over-long SHA512 input and sshd compares it to the stored "*". It needs password auth on, no PAM, and another user with a real password. Fix: apk upgrade and restart sshd, or disable password login. Ubuntu and Debian are not affected.

**Under-the-Hood Mechanics**

- A failure sentinel that equals a valid stored value turns an error into a match. Error values must be out of band and fail closed.

**AI / Applied AI Production Mapping**

- Check GPU bastions, sidecars and Alpine-based images that run sshd. The same fail-open shape appears in guardrail or authz calls that treat a timeout as "allow".

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  A["① user with no password, shadow holds star"]
  B["② 300 character password"]
  C1["③ crypt fails and returns star"]
  D["④ compare star with star"]
  E["⑤ login accepted, then doas to root"]
  A --> D
  B --> C1 --> D --> E
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class B,C1 data
  class D,E err
  class A ctrl
```

**Production Config / Debugging**
```bash
apk upgrade && rc-service sshd restart
sshd -T | grep -i passwordauthentication     # should be "no"
```

**Staff-Level Trade-Offs and Pitfalls**

- Upgrading the package without restarting leaves the old process running.
- Confirm your own exposure against the vendor advisory.

## AI guardrails: enforce in code at the action

- **Source:** [What Are AI Guardrails?](https://www.youtube.com/shorts/ig2JpD_sAHE)
- **Source Claims:** Check input (patterns, scope, injection classifier), actions and output. The strongest check is plain code on the tool: identity from the session not the chat, refund capped at amount paid, human approval above $100. Critical facts in replies should come from the database, not a second model's opinion.

**Under-the-Hood Mechanics**

- Classifiers and judge models are probabilistic; deterministic checks bound the worst case. Fail closed on guardrail errors.

**AI / Applied AI Production Mapping**

- Put policy in the tool server, scoped by the user's identity, so every agent and model inherits it. Stream output guardrails add latency or must allow retraction.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  I["① input"]
  G1["② input checks"]
  M["③ model"]
  T["④ tool with code policy"]
  H["⑤ human approval over limit"]
  O["⑥ output: facts from DB"]
  X["blocked and logged"]
  I --> G1 --> M --> T --> O
  T --> H
  G1 -.-> X
  T -.-> X
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class G1,T,H ctrl
  class I,M,O data
  class X err
```

**Production Config / Debugging**
```python
def refund(session, order_id, amount):
    order = db.order(order_id, customer_id=session.user_id)   # identity from session
    if not order or amount > order.paid - order.refunded: raise Denied
    if amount > 100: return request_approval(order, amount)
    return pay(order, amount, idempotency_key=f"refund:{order_id}:{amount}")
```

**Staff-Level Trade-Offs and Pitfalls**

- Lock the order row or use a constraint, or concurrent refunds exceed the cap.

## Quiz

1. Your RAG bot quoted another tenant's document. Where do you fix it, and why is a prompt instruction not enough?
2. An agent issued two refunds that together exceeded the order total, each passing checks. Why?
3. The injection classifier times out under load. Fail open or closed, and for which actions?

??? success "Answer key (try the quiz first)"

    1. Filter by the caller's permissions at retrieval. A prompt cannot guarantee withholding data already in context.
    2. Check-then-act race. Lock the row or enforce with a constraint and use idempotency keys. Per-call limits alone do not bound the sum.
    3. Closed for money, data and irreversible actions; degraded read-only answers can continue. Failing open hands attackers a load-based bypass.

## Hands-on lab

**Goal:** Exploit and fix an IDOR, compare TOTP with stored codes, and enforce a guardrail at the action.

**Needs:** Python 3.10+, nothing to install. **Time:** about 40 minutes.

!!! info "What has been tested"
    The script and the output below were run on macOS (Apple silicon). The commands under "Try it on real tools" were also run (Docker 28 where used; their output is not pasted here).

### 1. Get the script

Clone the repo (`git clone https://github.com/sagarneeli/engineering-playbook && cd engineering-playbook`), or save this as `labs/security-and-trust-boundaries.py`. Read it before running and predict the output.

```python
--8<-- "security-and-trust-boundaries.py"
```

### 2. Run the experiments

#### Experiment 1

**IDOR.** Alice changes the ID and reads Bob's record.

```bash
python3 labs/security-and-trust-boundaries.py idor broken
```

```text
alice reads 101: alice salary
alice reads 102: bob salary
```

#### Experiment 2

**Object-level check.** The server checks ownership on every read.

```bash
python3 labs/security-and-trust-boundaries.py idor fixed
```

```text
alice reads 101: alice salary
alice reads 102: 404 not found
```

#### Experiment 3

**OTP expiry.** TOTP expires by maths; a stored code expires by a timestamp and a used flag.

```bash
python3 labs/security-and-trust-boundaries.py otp
```

```text
RFC 6238 test time 59 -> 287082 (expected 287082)
checked  0s later with +/-1 step window: True
checked 30s later with +/-1 step window: True
checked 90s later with +/-1 step window: False
stored code, use #1: True
stored code, use #2: False
```

#### Experiment 4

**Guardrail only in the prompt.** The injected request goes through.

```bash
python3 labs/security-and-trust-boundaries.py guard prompt
```

```text
prompt -> refunded 5000
```

#### Experiment 5

**Guardrail at the action.** Code refuses it, whatever the model says.

```bash
python3 labs/security-and-trust-boundaries.py guard code
```

```text
code -> blocked: needs human approval
```

### 3. Change it yourself

- Add an attempt limit so a 6-digit code cannot be brute forced.
- Make TOTP reject a code that was already accepted.
- Add a second tool, `delete_account`, that is never allowed without approval.

### 4. Explain it back

1. Why return 404 rather than 403 here?
2. Why are unguessable IDs not authorization?
3. Where should an agent's permission check live?

### Try it on real tools (optional)

For the Alpine SSH report, do not test other people's hosts. Check your own images instead (any Alpine-based image works):

```bash
docker run --rm redis:7-alpine sh -c "cat /etc/alpine-release; grep '^root:' /etc/shadow"
```

An empty second field in the shadow line means no password is set. Compare your result with the official Alpine advisory.
