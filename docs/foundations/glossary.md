# Glossary

Every term that shows a definition when you hover over it.

| Term | Meaning |
|---|---|
| ACL | Access control list: who may access what |
| agent | A program that repeatedly asks a model what to do and does it |
| AKS | Azure's managed Kubernetes service |
| ANN | Approximate nearest neighbour: fast, nearly exact similarity search |
| anycast | Announcing one IP address from many places so users reach a nearby one |
| API | The set of requests one program offers to others |
| API server | The front door of Kubernetes: every component reads and writes through it |
| AS-path | The list of networks a BGP route passes through; shorter is usually preferred |
| autoscaler | Something that adds or removes copies or machines based on load |
| AWQ | A method for quantizing model weights to fewer bits |
| backoff | Waiting longer before each retry |
| batching | Processing several requests together |
| BestEffort | A pod with no requests or limits; first to be evicted when a node runs short |
| BGP | The protocol networks use to tell each other which addresses they can reach |
| binlog | MySQL's log of changes, used for replication and recovery |
| blast radius | How much is affected when something fails |
| BM25 | A classic keyword-ranking formula used by search engines |
| broker | A server that receives messages and passes them to consumers |
| canary | A small first share of traffic sent to a new version to catch problems |
| CAP | The theorem that during a network partition you choose consistency or availability |
| CD | Continuous delivery: automatically releasing changes that pass tests |
| CDN | Content delivery network: servers around the world holding copies of your files |
| cgroups | The Linux feature that caps how much CPU and memory processes use |
| checkpoint | Saving a running program's state so it can resume later |
| chunk | A piece of a document stored for search |
| CI | Continuous integration: automated build and test on each change |
| CID | Connection ID, used by QUIC to recognise a connection |
| CLI | Command line interface: a program you use by typing commands |
| cluster | A group of machines managed together as one system |
| CNI | Container network interface: the plug-in that gives pods their network |
| cold start | The delay while something starts from nothing |
| CONCURRENTLY | A Postgres option that builds an index without blocking writes |
| CONNECT | The HTTP method that asks a proxy to open a tunnel to another server |
| consumer | A program that reads messages |
| container | An ordinary process given a private view of the machine and limits on what it uses |
| context window | The most tokens a model can consider at once |
| control plane | The parts of Kubernetes that make decisions, as opposed to running your apps |
| controller | A program that repeatedly compares wanted state with actual state and fixes differences |
| cordon | Mark a node so no new pods are placed on it |
| CoreDNS | The DNS server inside a Kubernetes cluster |
| CPU | The computer's general-purpose processor |
| CRD | Custom resource definition: teaching Kubernetes a new kind of object |
| CRI | Container runtime interface: how the kubelet talks to the software that runs containers |
| CSI | Container storage interface: the plug-in standard for storage in Kubernetes |
| cuBLAS | NVIDIA's library of fast matrix maths |
| CUDA | NVIDIA's software for running programs on its GPUs |
| cuDNN | NVIDIA's library of fast neural network operations |
| daemon | A program running in the background, waiting for requests |
| DaemonSet | A rule to run one pod on every node |
| data plane | The parts that carry real traffic and do the work |
| DCGM | NVIDIA's tool for monitoring GPU health and usage |
| DDoS | An attack that floods a service from many machines at once |
| dead-letter queue | Where messages go after repeatedly failing |
| decode | The step where the model writes tokens one by one |
| Deployment | A Kubernetes object that keeps N identical pods running and updates them gradually |
| DiskPressure | A node condition meaning it is running low on disk, which leads to evictions |
| distillation | Training a small model to imitate a large one |
| DNS | The system turning names into IP addresses |
| drain | Cordon a node, then evict its pods so it can be worked on |
| EAGLE-style | A speculative decoding method that drafts using the large model's internal features |
| eBPF | Small verified programs that run inside the Linux kernel |
| ECMP | Spreading traffic across several network paths of equal cost |
| edge | Servers located close to users |
| egress | Network traffic leaving a system |
| EKS | Amazon's managed Kubernetes service |
| embedding | A list of numbers representing meaning |
| emptyDir | Temporary pod storage deleted with the pod |
| EndpointSlices | Kubernetes' lists of the pod addresses behind a Service |
| ETag | A version label on a web response, used to check whether a cached copy is current |
| etcd | The small, strongly consistent database holding the whole cluster state |
| evict | Ask a pod to stop so it can be recreated elsewhere |
| EXPLAIN | The SQL command that shows how a query will be run |
| fan-out | Delivering one message to many recipients |
| gateway | A single entry point in front of a group of services |
| GB | Gigabyte, about a billion bytes |
| GDPR | European law on personal data |
| GiB | Gibibyte, about 1.07 billion bytes |
| GitOps | Keeping the wanted state in Git and having a tool apply it automatically |
| GKE | Google's managed Kubernetes service |
| GPTQ | A method for quantizing model weights to fewer bits |
| GPU | A chip with thousands of small cores for parallel maths |
| gRPC | A way for services to call each other over HTTP/2 |
| GSO/GRO | Kernel features that handle many network packets in one batch |
| guardrail | A check that limits what a model or agent can do |
| gVisor | A sandbox that answers a container's system calls itself instead of passing them to the host kernel |
| HA | High availability: designed to keep working when a part fails |
| harness | Everything around a model that lets it do real work |
| HMAC | A code that proves a message came from someone holding a secret |
| HNSW | A graph-shaped index for finding similar vectors quickly |
| HoL | Head of line: one stuck item blocking those behind it |
| hostPath | A volume that exposes a folder of the node to a pod |
| HPA | Horizontal Pod Autoscaler: changes the number of pods based on a metric |
| HTTP/2 | A version of HTTP that sends many requests over one connection |
| hypervisor | Software that runs virtual machines |
| IAM | Identity and access management: a cloud's permission system |
| ICMP | The protocol networks use for errors and diagnostics such as ping |
| idempotent | Doing it twice has the same effect as doing it once |
| IDOR | Insecure direct object reference: reaching another user's data by changing an ID |
| image | The packaged files a container starts from |
| index | A sorted copy of data that makes lookups fast |
| inference | Running a trained model to get an answer |
| ingress | The entry point that routes outside web traffic to Services |
| IVF | A vector index that searches only the most promising clusters |
| jitter | Added randomness so clients do not all act at once |
| JSON | A plain text format for structured data |
| KB | Kilobyte, about a thousand bytes |
| KEDA | An add-on that scales pods from event sources such as queue length |
| kernel | The core of the operating system, which controls the hardware |
| KL | Kullback-Leibler divergence: a measure of how different two probability lists are |
| kubectl | The command line tool for talking to a Kubernetes cluster |
| kubelet | The agent on each node that starts containers and reports their health |
| KV cache | Saved intermediate results for earlier tokens so they are not recomputed |
| latency | How long one operation takes |
| LeaderWorkerSet | A Kubernetes object that manages a group of pods as one unit |
| LLM | Large language model: predicts the next piece of text |
| load balancer | Spreads requests across several servers |
| LSM | Linux security module, such as AppArmor or SELinux, that restricts what processes may do |
| manifest | A YAML file describing a Kubernetes object |
| maxSurge | How many extra pods a rollout may create |
| maxUnavailable | How many pods a rollout may take down at once |
| MB | Megabyte, about a million bytes |
| MCP | Model Context Protocol: a standard way to offer tools to agents |
| microVM | A very small, fast-starting virtual machine with its own kernel |
| MIG | Splitting one NVIDIA GPU into several isolated smaller ones |
| minAvailable | The number of pods a disruption budget insists on keeping up |
| MITM | Man in the middle: a party that reads or changes traffic between two others |
| MRR | Mean reciprocal rank: how high the first relevant result appears |
| mTLS | TLS where both sides prove their identity |
| MTU | The largest packet a network link can carry |
| multi-tenant | One system shared by separate customers |
| MVCC | Multi-version concurrency control: readers see a consistent version while others write |
| namespace | A private view or grouping: in Linux it isolates a process, in Kubernetes it groups objects |
| NAT | Network address translation: swapping private addresses for a public one |
| NCCL | NVIDIA's library for GPUs to exchange data |
| NDCG | A score for whether relevant results are ranked near the top |
| NetworkPolicy | A Kubernetes firewall rule for which pods may talk to what |
| NIC | Network interface card |
| node | One machine (physical or virtual) in a cluster |
| OAuth | A standard way to grant a program limited access without giving it your password |
| offset | A reader's position in a log |
| OOM | Out of memory |
| OOMKilled | Kubernetes or Docker reporting that a container was killed for using too much memory |
| origin | Your real server, behind the caches |
| p99 | The time that 99 percent of requests beat; a measure of the slow tail |
| PACELC | An extension of CAP: even without partitions you trade latency against consistency |
| partition | A slice of data or a log; also a network split that stops machines talking |
| PCIe | The connection between a GPU and the rest of the computer |
| PDB | PodDisruptionBudget: a limit on how many pods may be taken down on purpose at once |
| PersistentVolume | Disk storage that outlives any pod |
| PID | Process ID |
| PII | Personally identifiable information |
| PITR | Point-in-time recovery: restoring a database to a chosen moment |
| pod | The smallest thing Kubernetes runs: one or more containers sharing an IP address |
| PodDisruptionBudget | A rule limiting how many pods of an app may be taken down on purpose at once |
| PoP | Point of presence: one of a provider's locations |
| PP | Pipeline parallelism: splitting a model's layers across GPUs |
| prefill | The step where the model reads the prompt |
| primary | The one copy that accepts writes |
| probe | A repeated health check run by the kubelet |
| process | A running program |
| prompt | Everything sent to a model |
| prompt injection | Hidden instructions in content that steer a model into misbehaving |
| proxy | A go-between that forwards requests |
| PV | PersistentVolume: disk that outlives a pod |
| QoS | Quality of service: how delivery or priority is guaranteed |
| quantization | Storing weights with fewer bits to save memory |
| QUIC | A newer transport protocol over UDP, used by HTTP/3 |
| quorum | A majority of copies that must agree before a write counts |
| RAG | Retrieval-augmented generation: search documents and give the results to the model |
| RAM | The computer's main memory |
| RBAC | Role-based access control: permissions granted to roles, roles granted to identities |
| registry | A server that stores container images |
| replica | A live copy of data, usually used for reads |
| ReplicaSet | The object a Deployment uses to keep the right number of pods |
| reranker | A second, more careful model that reorders search results |
| REST | A common style of web API |
| RNG/entropy | The source of random numbers, used for keys |
| rollout | Replacing the running version of an app with a new one |
| RPO | Recovery point objective: how much recent data may be lost |
| RTO | Recovery time objective: how long recovery may take |
| RTT | Round-trip time: how long a message and its reply take |
| RunPodSandbox | The runtime call that creates a pod's shared environment |
| RuntimeClass | A Kubernetes setting choosing which container runtime runs a pod |
| SaaS | Software as a service: software you use over the internet |
| scheduler | The component that picks which node a new pod runs on |
| SDK | A library that makes an API easier to use |
| seccomp | A Linux filter limiting which system calls a process may make |
| Service | A stable name and address in front of a changing set of pods |
| service mesh | A layer of proxies that manages traffic between services |
| ServiceAccount | The identity a pod uses inside Kubernetes |
| SHA512 | A hash function |
| shard | One slice of data held on its own server |
| sidecar | A helper container running beside the main one in a pod |
| SIGKILL | The signal that ends a process immediately |
| SIGSEGV | The signal for an invalid memory access |
| SIGTERM | The signal politely asking a process to stop |
| SKU | A specific hardware or product variant |
| SMS | Text message |
| snapshot | A saved copy of data or memory at one moment |
| SNATed | Had its source address rewritten by NAT |
| SNI | The part of a TLS handshake naming the site being visited |
| span | One timed step within a traced request |
| SPOF | Single point of failure: one part whose loss takes everything down |
| SQL | The language for querying databases |
| SSE | Server-sent events: a server pushing a stream of messages over HTTP |
| stampede | Many requests missing a cache at once and hitting the source together |
| StatefulSet | A Kubernetes object for pods that need stable names and their own disks |
| syscall | System call: a program's request to the kernel |
| system call | A program's request to the kernel to do something, such as open a file |
| TCP | A protocol that delivers data reliably and in order |
| TensorRT | NVIDIA's software for running models faster |
| throughput | How much work is done per unit of time |
| TLS | The encryption used by HTTPS |
| token | A piece of text, often part of a word, that models read and write |
| TokenReview | The Kubernetes call that checks whether a token is genuine |
| TOTP | Time-based one-time password, the codes in authenticator apps |
| TP | Tensor parallelism: splitting every layer across GPUs |
| trace | The record of one request across all services |
| transaction | Changes that all happen or none do |
| Triton | NVIDIA's model serving software |
| TTFT | Time to first token: the wait before output starts |
| TTL | Time to live: how long something stays valid |
| UDP | A protocol that just sends packets, with no delivery guarantee |
| uncordon | Allow new pods on a node again |
| URL | A web address |
| UUIDv4 | A random 128-bit identifier |
| vector | A list of numbers |
| VFIO/passthrough | Handing a physical device directly to a virtual machine |
| vGPU | A virtual GPU: one physical GPU shared between virtual machines |
| vLLM | A popular server for running language models efficiently |
| VM | Virtual machine |
| VMM | Virtual machine monitor: the program that runs a virtual machine |
| volume | Storage kept outside a container so data survives it |
| VOLUME | A Dockerfile instruction declaring storage kept outside the container |
| VolumeSnapshots | Kubernetes objects that take point-in-time copies of disks |
| VRAM | The GPU's own fast memory |
| WAL | Write-ahead log: changes are recorded here first so they can be replayed |
| WebSocket | A long-lived two-way connection between client and server |
| weights | The learned numbers that make up a model |
| XDP | A way to process packets in the Linux kernel as soon as they arrive |
| YAML | A plain text format for configuration |
