# Engineering Playbook

Study notes on infrastructure, distributed systems and applied AI, written for senior engineers. Each concept covers internals, how it shows up in AI systems, a diagram, a config or command, and trade-offs, followed by a quiz.

Each page ends with a **hands-on lab**: a small script in `labs/` with experiments to run, the output to expect, things to change, and optional steps with real tools.

**New to a subject?** Every page opens with *Before you start*, which explains its terms. Terms with a dotted underline show a definition on hover. The shared basics are in Foundations: [containers](foundations/containers.md), [Kubernetes](foundations/kubernetes.md), [networking](foundations/networking.md), [databases](foundations/databases.md), [language models](foundations/language-models.md) and the [glossary](foundations/glossary.md).

## Topics

### AI and LLM Systems

- [Isolation and Runtime](ai-and-llm/isolation-and-runtime.md)
- [Compute, Scheduling and Model Placement](ai-and-llm/compute-scheduling-and-model-placement.md)
- [AI Systems Engineering](ai-and-llm/ai-systems-engineering.md)
- [Agent Tooling](ai-and-llm/agent-tooling.md)
- [LLM Serving Performance](ai-and-llm/llm-serving-performance.md)
- [Inside the Serving GPU](ai-and-llm/inside-the-serving-gpu.md)
- [Context, Sampling and Scheduling](ai-and-llm/context-sampling-and-scheduling.md)
- [Indexing](ai-and-llm/indexing.md)
- [Retrieval Quality and Safety](ai-and-llm/retrieval-quality-and-safety.md)
- [Harness and Protocol](ai-and-llm/harness-and-protocol.md)
- [Agents in Operations](ai-and-llm/agents-in-operations.md)

### Kubernetes and Reliability

- [Reliability](kubernetes-and-reliability/reliability.md)
- [Identity, Storage and Network Plumbing](kubernetes-and-reliability/identity-storage-and-network-plumbing.md)
- [Kubernetes Internals](kubernetes-and-reliability/kubernetes-internals.md)
- [Health, Resources and Rollouts](kubernetes-and-reliability/health-resources-and-rollouts.md)
- [Control Plane Operations](kubernetes-and-reliability/control-plane-operations.md)

### Networking and Delivery

- [Network Data Plane](networking-and-delivery/network-data-plane.md)
- [Edge and Blast-Radius Control](networking-and-delivery/edge-and-blast-radius-control.md)
- [Caching and Edge Delivery](networking-and-delivery/caching-and-edge-delivery.md)
- [Real-Time Delivery and Routing](networking-and-delivery/real-time-delivery-and-routing.md)
- [Protocols and Fan-out](networking-and-delivery/protocols-and-fan-out.md)
- [Traffic, Quotas and Scale](networking-and-delivery/traffic-quotas-and-scale.md)

### Data and Distributed Systems

- [Messaging and Event Backbones](data-and-distributed-systems/messaging-and-event-backbones.md)
- [Data Layer](data-and-distributed-systems/data-layer.md)
- [Data Scaling](data-and-distributed-systems/data-scaling.md)
- [Distributed Data and Load](data-and-distributed-systems/distributed-data-and-load.md)

### Security and Observability

- [Security and Trust Boundaries](security-and-observability/security-and-trust-boundaries.md)
- [Observability](security-and-observability/observability.md)

## About the content

The concepts are prompted by [KodeKloud's YouTube Shorts](https://www.youtube.com/@KodeKloud/shorts), and each one links its source video. This is an unofficial study resource, not affiliated with or endorsed by KodeKloud.

In each concept, **Source Claims** summarises what the video says and has not been independently verified. Everything else is elaboration written with AI assistance. Commands and configs inside the concept sections have not been run, so check them against current documentation before using them. Each lab states what was tested.
