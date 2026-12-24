# Networking from zero

## Addresses

Every machine on a network has an **IP address**. A **port** is a number saying which program on that machine you mean: a web server usually listens on 443. **DNS** turns names such as example.com into IP addresses.

## Packets

Data is cut into **packets** that travel separately. **Routers** pass each packet on toward its destination.

## The layers

| Layer | Job | Example |
|---|---|---|
| Application | What the message means | HTTP, DNS |
| Security | Encrypt and prove identity | TLS |
| Transport | Deliver between programs | TCP, UDP |
| Internet | Get across networks | IP |
| Link | Reach the next device | Ethernet, Wi-Fi |

**TCP** delivers everything, in order, resending what is lost. **UDP** just sends; anything more is up to the program. A **round trip** (RTT) is the time for a message to go and a reply to return, and setting up a connection costs several.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
sequenceDiagram
  participant C as Client
  participant S as Server
  C->>S: ① TCP: can we talk
  S-->>C: ② yes
  C->>S: ③ TLS: agree on encryption keys
  S-->>C: ④ agreed
  C->>S: ⑤ HTTP: GET /page
  S-->>C: ⑥ 200 and the page
```

## Middlemen

A **proxy** passes requests on for someone else. A **load balancer** spreads requests over several servers. A **cache** keeps copies of answers. A **gateway** is the single entry point in front of a group of services. An **edge** location is a server close to users, and the **origin** is your real server.
