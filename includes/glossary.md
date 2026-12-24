*[cluster]: A group of machines managed together as one system
*[Cluster]: A group of machines managed together as one system
*[clusters]: A group of machines managed together as one system
*[Clusters]: A group of machines managed together as one system
*[node]: One machine (physical or virtual) in a cluster
*[Node]: One machine (physical or virtual) in a cluster
*[nodes]: One machine (physical or virtual) in a cluster
*[Nodes]: One machine (physical or virtual) in a cluster
*[pod]: The smallest thing Kubernetes runs: one or more containers sharing an IP address
*[Pod]: The smallest thing Kubernetes runs: one or more containers sharing an IP address
*[pods]: The smallest thing Kubernetes runs: one or more containers sharing an IP address
*[Pods]: The smallest thing Kubernetes runs: one or more containers sharing an IP address
*[control plane]: The parts of Kubernetes that make decisions, as opposed to running your apps
*[Control plane]: The parts of Kubernetes that make decisions, as opposed to running your apps
*[control planes]: The parts of Kubernetes that make decisions, as opposed to running your apps
*[Control planes]: The parts of Kubernetes that make decisions, as opposed to running your apps
*[data plane]: The parts that carry real traffic and do the work
*[Data plane]: The parts that carry real traffic and do the work
*[data planes]: The parts that carry real traffic and do the work
*[Data planes]: The parts that carry real traffic and do the work
*[API server]: The front door of Kubernetes: every component reads and writes through it
*[API servers]: The front door of Kubernetes: every component reads and writes through it
*[etcd]: The small, strongly consistent database holding the whole cluster state
*[Etcd]: The small, strongly consistent database holding the whole cluster state
*[etcds]: The small, strongly consistent database holding the whole cluster state
*[Etcds]: The small, strongly consistent database holding the whole cluster state
*[scheduler]: The component that picks which node a new pod runs on
*[Scheduler]: The component that picks which node a new pod runs on
*[schedulers]: The component that picks which node a new pod runs on
*[Schedulers]: The component that picks which node a new pod runs on
*[kubelet]: The agent on each node that starts containers and reports their health
*[Kubelet]: The agent on each node that starts containers and reports their health
*[kubelets]: The agent on each node that starts containers and reports their health
*[Kubelets]: The agent on each node that starts containers and reports their health
*[kubectl]: The command line tool for talking to a Kubernetes cluster
*[Kubectl]: The command line tool for talking to a Kubernetes cluster
*[kubectls]: The command line tool for talking to a Kubernetes cluster
*[Kubectls]: The command line tool for talking to a Kubernetes cluster
*[controller]: A program that repeatedly compares wanted state with actual state and fixes differences
*[Controller]: A program that repeatedly compares wanted state with actual state and fixes differences
*[controllers]: A program that repeatedly compares wanted state with actual state and fixes differences
*[Controllers]: A program that repeatedly compares wanted state with actual state and fixes differences
*[Deployment]: A Kubernetes object that keeps N identical pods running and updates them gradually
*[Deployments]: A Kubernetes object that keeps N identical pods running and updates them gradually
*[ReplicaSet]: The object a Deployment uses to keep the right number of pods
*[ReplicaSets]: The object a Deployment uses to keep the right number of pods
*[DaemonSet]: A rule to run one pod on every node
*[DaemonSets]: A rule to run one pod on every node
*[Service]: A stable name and address in front of a changing set of pods
*[Services]: A stable name and address in front of a changing set of pods
*[namespace]: A private view or grouping: in Linux it isolates a process, in Kubernetes it groups objects
*[Namespace]: A private view or grouping: in Linux it isolates a process, in Kubernetes it groups objects
*[namespaces]: A private view or grouping: in Linux it isolates a process, in Kubernetes it groups objects
*[Namespaces]: A private view or grouping: in Linux it isolates a process, in Kubernetes it groups objects
*[manifest]: A YAML file describing a Kubernetes object
*[Manifest]: A YAML file describing a Kubernetes object
*[manifests]: A YAML file describing a Kubernetes object
*[Manifests]: A YAML file describing a Kubernetes object
*[cordon]: Mark a node so no new pods are placed on it
*[Cordon]: Mark a node so no new pods are placed on it
*[cordons]: Mark a node so no new pods are placed on it
*[Cordons]: Mark a node so no new pods are placed on it
*[drain]: Cordon a node, then evict its pods so it can be worked on
*[Drain]: Cordon a node, then evict its pods so it can be worked on
*[drains]: Cordon a node, then evict its pods so it can be worked on
*[Drains]: Cordon a node, then evict its pods so it can be worked on
*[uncordon]: Allow new pods on a node again
*[Uncordon]: Allow new pods on a node again
*[uncordons]: Allow new pods on a node again
*[Uncordons]: Allow new pods on a node again
*[evict]: Ask a pod to stop so it can be recreated elsewhere
*[Evict]: Ask a pod to stop so it can be recreated elsewhere
*[evicts]: Ask a pod to stop so it can be recreated elsewhere
*[Evicts]: Ask a pod to stop so it can be recreated elsewhere
*[PodDisruptionBudget]: A rule limiting how many pods of an app may be taken down on purpose at once
*[PodDisruptionBudgets]: A rule limiting how many pods of an app may be taken down on purpose at once
*[PDB]: PodDisruptionBudget: a limit on how many pods may be taken down on purpose at once
*[PDBs]: PodDisruptionBudget: a limit on how many pods may be taken down on purpose at once
*[quorum]: A majority of copies that must agree before a write counts
*[Quorum]: A majority of copies that must agree before a write counts
*[quorums]: A majority of copies that must agree before a write counts
*[Quorums]: A majority of copies that must agree before a write counts
*[snapshot]: A saved copy of data or memory at one moment
*[Snapshot]: A saved copy of data or memory at one moment
*[snapshots]: A saved copy of data or memory at one moment
*[Snapshots]: A saved copy of data or memory at one moment
*[probe]: A repeated health check run by the kubelet
*[Probe]: A repeated health check run by the kubelet
*[probes]: A repeated health check run by the kubelet
*[Probes]: A repeated health check run by the kubelet
*[sidecar]: A helper container running beside the main one in a pod
*[Sidecar]: A helper container running beside the main one in a pod
*[sidecars]: A helper container running beside the main one in a pod
*[Sidecars]: A helper container running beside the main one in a pod
*[ServiceAccount]: The identity a pod uses inside Kubernetes
*[ServiceAccounts]: The identity a pod uses inside Kubernetes
*[RBAC]: Role-based access control: permissions granted to roles, roles granted to identities
*[RBACs]: Role-based access control: permissions granted to roles, roles granted to identities
*[rollout]: Replacing the running version of an app with a new one
*[Rollout]: Replacing the running version of an app with a new one
*[rollouts]: Replacing the running version of an app with a new one
*[Rollouts]: Replacing the running version of an app with a new one
*[canary]: A small first share of traffic sent to a new version to catch problems
*[Canary]: A small first share of traffic sent to a new version to catch problems
*[canarys]: A small first share of traffic sent to a new version to catch problems
*[Canarys]: A small first share of traffic sent to a new version to catch problems
*[ingress]: The entry point that routes outside web traffic to Services
*[Ingress]: The entry point that routes outside web traffic to Services
*[service mesh]: A layer of proxies that manages traffic between services
*[Service mesh]: A layer of proxies that manages traffic between services
*[service meshs]: A layer of proxies that manages traffic between services
*[Service meshs]: A layer of proxies that manages traffic between services
*[autoscaler]: Something that adds or removes copies or machines based on load
*[Autoscaler]: Something that adds or removes copies or machines based on load
*[autoscalers]: Something that adds or removes copies or machines based on load
*[Autoscalers]: Something that adds or removes copies or machines based on load
*[HPA]: Horizontal Pod Autoscaler: changes the number of pods based on a metric
*[HPAs]: Horizontal Pod Autoscaler: changes the number of pods based on a metric
*[KEDA]: An add-on that scales pods from event sources such as queue length
*[KEDAs]: An add-on that scales pods from event sources such as queue length
*[RuntimeClass]: A Kubernetes setting choosing which container runtime runs a pod
*[NetworkPolicy]: A Kubernetes firewall rule for which pods may talk to what
*[NetworkPolicys]: A Kubernetes firewall rule for which pods may talk to what
*[PersistentVolume]: Disk storage that outlives any pod
*[PersistentVolumes]: Disk storage that outlives any pod
*[CRD]: Custom resource definition: teaching Kubernetes a new kind of object
*[CRDs]: Custom resource definition: teaching Kubernetes a new kind of object
*[kernel]: The core of the operating system, which controls the hardware
*[Kernel]: The core of the operating system, which controls the hardware
*[kernels]: The core of the operating system, which controls the hardware
*[Kernels]: The core of the operating system, which controls the hardware
*[system call]: A program's request to the kernel to do something, such as open a file
*[System call]: A program's request to the kernel to do something, such as open a file
*[system calls]: A program's request to the kernel to do something, such as open a file
*[System calls]: A program's request to the kernel to do something, such as open a file
*[syscall]: System call: a program's request to the kernel
*[Syscall]: System call: a program's request to the kernel
*[syscalls]: System call: a program's request to the kernel
*[Syscalls]: System call: a program's request to the kernel
*[process]: A running program
*[Process]: A running program
*[container]: An ordinary process given a private view of the machine and limits on what it uses
*[Container]: An ordinary process given a private view of the machine and limits on what it uses
*[containers]: An ordinary process given a private view of the machine and limits on what it uses
*[Containers]: An ordinary process given a private view of the machine and limits on what it uses
*[image]: The packaged files a container starts from
*[Image]: The packaged files a container starts from
*[images]: The packaged files a container starts from
*[Images]: The packaged files a container starts from
*[registry]: A server that stores container images
*[Registry]: A server that stores container images
*[registrys]: A server that stores container images
*[Registrys]: A server that stores container images
*[volume]: Storage kept outside a container so data survives it
*[Volume]: Storage kept outside a container so data survives it
*[volumes]: Storage kept outside a container so data survives it
*[Volumes]: Storage kept outside a container so data survives it
*[cgroups]: The Linux feature that caps how much CPU and memory processes use
*[Cgroups]: The Linux feature that caps how much CPU and memory processes use
*[seccomp]: A Linux filter limiting which system calls a process may make
*[Seccomp]: A Linux filter limiting which system calls a process may make
*[seccomps]: A Linux filter limiting which system calls a process may make
*[Seccomps]: A Linux filter limiting which system calls a process may make
*[hypervisor]: Software that runs virtual machines
*[Hypervisor]: Software that runs virtual machines
*[hypervisors]: Software that runs virtual machines
*[Hypervisors]: Software that runs virtual machines
*[microVM]: A very small, fast-starting virtual machine with its own kernel
*[MicroVM]: A very small, fast-starting virtual machine with its own kernel
*[microVMs]: A very small, fast-starting virtual machine with its own kernel
*[MicroVMs]: A very small, fast-starting virtual machine with its own kernel
*[gVisor]: A sandbox that answers a container's system calls itself instead of passing them to the host kernel
*[GVisor]: A sandbox that answers a container's system calls itself instead of passing them to the host kernel
*[gVisors]: A sandbox that answers a container's system calls itself instead of passing them to the host kernel
*[GVisors]: A sandbox that answers a container's system calls itself instead of passing them to the host kernel
*[daemon]: A program running in the background, waiting for requests
*[Daemon]: A program running in the background, waiting for requests
*[daemons]: A program running in the background, waiting for requests
*[Daemons]: A program running in the background, waiting for requests
*[egress]: Network traffic leaving a system
*[Egress]: Network traffic leaving a system
*[proxy]: A go-between that forwards requests
*[Proxy]: A go-between that forwards requests
*[proxys]: A go-between that forwards requests
*[Proxys]: A go-between that forwards requests
*[gateway]: A single entry point in front of a group of services
*[Gateway]: A single entry point in front of a group of services
*[gateways]: A single entry point in front of a group of services
*[Gateways]: A single entry point in front of a group of services
*[load balancer]: Spreads requests across several servers
*[Load balancer]: Spreads requests across several servers
*[load balancers]: Spreads requests across several servers
*[Load balancers]: Spreads requests across several servers
*[TLS]: The encryption used by HTTPS
*[TLSs]: The encryption used by HTTPS
*[TCP]: A protocol that delivers data reliably and in order
*[TCPs]: A protocol that delivers data reliably and in order
*[UDP]: A protocol that just sends packets, with no delivery guarantee
*[UDPs]: A protocol that just sends packets, with no delivery guarantee
*[QUIC]: A newer transport protocol over UDP, used by HTTP/3
*[QUICs]: A newer transport protocol over UDP, used by HTTP/3
*[HTTP/2]: A version of HTTP that sends many requests over one connection
*[HTTP/2s]: A version of HTTP that sends many requests over one connection
*[RTT]: Round-trip time: how long a message and its reply take
*[RTTs]: Round-trip time: how long a message and its reply take
*[DNS]: The system turning names into IP addresses
*[DNSs]: The system turning names into IP addresses
*[TTL]: Time to live: how long something stays valid
*[TTLs]: Time to live: how long something stays valid
*[NAT]: Network address translation: swapping private addresses for a public one
*[NATs]: Network address translation: swapping private addresses for a public one
*[BGP]: The protocol networks use to tell each other which addresses they can reach
*[BGPs]: The protocol networks use to tell each other which addresses they can reach
*[anycast]: Announcing one IP address from many places so users reach a nearby one
*[Anycast]: Announcing one IP address from many places so users reach a nearby one
*[anycasts]: Announcing one IP address from many places so users reach a nearby one
*[Anycasts]: Announcing one IP address from many places so users reach a nearby one
*[CDN]: Content delivery network: servers around the world holding copies of your files
*[CDNs]: Content delivery network: servers around the world holding copies of your files
*[origin]: Your real server, behind the caches
*[Origin]: Your real server, behind the caches
*[origins]: Your real server, behind the caches
*[Origins]: Your real server, behind the caches
*[edge]: Servers located close to users
*[Edge]: Servers located close to users
*[edges]: Servers located close to users
*[Edges]: Servers located close to users
*[MTU]: The largest packet a network link can carry
*[MTUs]: The largest packet a network link can carry
*[ICMP]: The protocol networks use for errors and diagnostics such as ping
*[ICMPs]: The protocol networks use for errors and diagnostics such as ping
*[XDP]: A way to process packets in the Linux kernel as soon as they arrive
*[XDPs]: A way to process packets in the Linux kernel as soon as they arrive
*[eBPF]: Small verified programs that run inside the Linux kernel
*[EBPF]: Small verified programs that run inside the Linux kernel
*[eBPFs]: Small verified programs that run inside the Linux kernel
*[EBPFs]: Small verified programs that run inside the Linux kernel
*[DDoS]: An attack that floods a service from many machines at once
*[DDoSs]: An attack that floods a service from many machines at once
*[SSE]: Server-sent events: a server pushing a stream of messages over HTTP
*[SSEs]: Server-sent events: a server pushing a stream of messages over HTTP
*[WebSocket]: A long-lived two-way connection between client and server
*[WebSockets]: A long-lived two-way connection between client and server
*[gRPC]: A way for services to call each other over HTTP/2
*[GRPC]: A way for services to call each other over HTTP/2
*[gRPCs]: A way for services to call each other over HTTP/2
*[GRPCs]: A way for services to call each other over HTTP/2
*[idempotent]: Doing it twice has the same effect as doing it once
*[Idempotent]: Doing it twice has the same effect as doing it once
*[idempotents]: Doing it twice has the same effect as doing it once
*[Idempotents]: Doing it twice has the same effect as doing it once
*[latency]: How long one operation takes
*[Latency]: How long one operation takes
*[latencys]: How long one operation takes
*[Latencys]: How long one operation takes
*[throughput]: How much work is done per unit of time
*[Throughput]: How much work is done per unit of time
*[throughputs]: How much work is done per unit of time
*[Throughputs]: How much work is done per unit of time
*[p99]: The time that 99 percent of requests beat; a measure of the slow tail
*[P99]: The time that 99 percent of requests beat; a measure of the slow tail
*[p99s]: The time that 99 percent of requests beat; a measure of the slow tail
*[P99s]: The time that 99 percent of requests beat; a measure of the slow tail
*[backoff]: Waiting longer before each retry
*[Backoff]: Waiting longer before each retry
*[backoffs]: Waiting longer before each retry
*[Backoffs]: Waiting longer before each retry
*[jitter]: Added randomness so clients do not all act at once
*[Jitter]: Added randomness so clients do not all act at once
*[jitters]: Added randomness so clients do not all act at once
*[Jitters]: Added randomness so clients do not all act at once
*[stampede]: Many requests missing a cache at once and hitting the source together
*[Stampede]: Many requests missing a cache at once and hitting the source together
*[stampedes]: Many requests missing a cache at once and hitting the source together
*[Stampedes]: Many requests missing a cache at once and hitting the source together
*[fan-out]: Delivering one message to many recipients
*[Fan-out]: Delivering one message to many recipients
*[fan-outs]: Delivering one message to many recipients
*[Fan-outs]: Delivering one message to many recipients
*[blast radius]: How much is affected when something fails
*[Blast radius]: How much is affected when something fails
*[cold start]: The delay while something starts from nothing
*[Cold start]: The delay while something starts from nothing
*[cold starts]: The delay while something starts from nothing
*[Cold starts]: The delay while something starts from nothing
*[checkpoint]: Saving a running program's state so it can resume later
*[Checkpoint]: Saving a running program's state so it can resume later
*[checkpoints]: Saving a running program's state so it can resume later
*[Checkpoints]: Saving a running program's state so it can resume later
*[multi-tenant]: One system shared by separate customers
*[Multi-tenant]: One system shared by separate customers
*[multi-tenants]: One system shared by separate customers
*[Multi-tenants]: One system shared by separate customers
*[SPOF]: Single point of failure: one part whose loss takes everything down
*[SPOFs]: Single point of failure: one part whose loss takes everything down
*[CI]: Continuous integration: automated build and test on each change
*[CIs]: Continuous integration: automated build and test on each change
*[YAML]: A plain text format for configuration
*[YAMLs]: A plain text format for configuration
*[JSON]: A plain text format for structured data
*[JSONs]: A plain text format for structured data
*[API]: The set of requests one program offers to others
*[APIs]: The set of requests one program offers to others
*[SDK]: A library that makes an API easier to use
*[SDKs]: A library that makes an API easier to use
*[index]: A sorted copy of data that makes lookups fast
*[Index]: A sorted copy of data that makes lookups fast
*[indexs]: A sorted copy of data that makes lookups fast
*[Indexs]: A sorted copy of data that makes lookups fast
*[transaction]: Changes that all happen or none do
*[Transaction]: Changes that all happen or none do
*[transactions]: Changes that all happen or none do
*[Transactions]: Changes that all happen or none do
*[WAL]: Write-ahead log: changes are recorded here first so they can be replayed
*[WALs]: Write-ahead log: changes are recorded here first so they can be replayed
*[binlog]: MySQL's log of changes, used for replication and recovery
*[Binlog]: MySQL's log of changes, used for replication and recovery
*[binlogs]: MySQL's log of changes, used for replication and recovery
*[Binlogs]: MySQL's log of changes, used for replication and recovery
*[replica]: A live copy of data, usually used for reads
*[Replica]: A live copy of data, usually used for reads
*[replicas]: A live copy of data, usually used for reads
*[Replicas]: A live copy of data, usually used for reads
*[shard]: One slice of data held on its own server
*[Shard]: One slice of data held on its own server
*[shards]: One slice of data held on its own server
*[Shards]: One slice of data held on its own server
*[partition]: A slice of data or a log; also a network split that stops machines talking
*[Partition]: A slice of data or a log; also a network split that stops machines talking
*[partitions]: A slice of data or a log; also a network split that stops machines talking
*[Partitions]: A slice of data or a log; also a network split that stops machines talking
*[primary]: The one copy that accepts writes
*[Primary]: The one copy that accepts writes
*[primarys]: The one copy that accepts writes
*[Primarys]: The one copy that accepts writes
*[RPO]: Recovery point objective: how much recent data may be lost
*[RPOs]: Recovery point objective: how much recent data may be lost
*[RTO]: Recovery time objective: how long recovery may take
*[RTOs]: Recovery time objective: how long recovery may take
*[broker]: A server that receives messages and passes them to consumers
*[Broker]: A server that receives messages and passes them to consumers
*[brokers]: A server that receives messages and passes them to consumers
*[Brokers]: A server that receives messages and passes them to consumers
*[consumer]: A program that reads messages
*[Consumer]: A program that reads messages
*[consumers]: A program that reads messages
*[Consumers]: A program that reads messages
*[offset]: A reader's position in a log
*[Offset]: A reader's position in a log
*[offsets]: A reader's position in a log
*[Offsets]: A reader's position in a log
*[dead-letter queue]: Where messages go after repeatedly failing
*[Dead-letter queue]: Where messages go after repeatedly failing
*[dead-letter queues]: Where messages go after repeatedly failing
*[Dead-letter queues]: Where messages go after repeatedly failing
*[span]: One timed step within a traced request
*[Span]: One timed step within a traced request
*[spans]: One timed step within a traced request
*[Spans]: One timed step within a traced request
*[trace]: The record of one request across all services
*[Trace]: The record of one request across all services
*[traces]: The record of one request across all services
*[Traces]: The record of one request across all services
*[IDOR]: Insecure direct object reference: reaching another user's data by changing an ID
*[IDORs]: Insecure direct object reference: reaching another user's data by changing an ID
*[TOTP]: Time-based one-time password, the codes in authenticator apps
*[TOTPs]: Time-based one-time password, the codes in authenticator apps
*[HMAC]: A code that proves a message came from someone holding a secret
*[HMACs]: A code that proves a message came from someone holding a secret
*[prompt injection]: Hidden instructions in content that steer a model into misbehaving
*[Prompt injection]: Hidden instructions in content that steer a model into misbehaving
*[prompt injections]: Hidden instructions in content that steer a model into misbehaving
*[Prompt injections]: Hidden instructions in content that steer a model into misbehaving
*[guardrail]: A check that limits what a model or agent can do
*[Guardrail]: A check that limits what a model or agent can do
*[guardrails]: A check that limits what a model or agent can do
*[Guardrails]: A check that limits what a model or agent can do
*[LLM]: Large language model: predicts the next piece of text
*[LLMs]: Large language model: predicts the next piece of text
*[token]: A piece of text, often part of a word, that models read and write
*[Token]: A piece of text, often part of a word, that models read and write
*[tokens]: A piece of text, often part of a word, that models read and write
*[Tokens]: A piece of text, often part of a word, that models read and write
*[inference]: Running a trained model to get an answer
*[Inference]: Running a trained model to get an answer
*[inferences]: Running a trained model to get an answer
*[Inferences]: Running a trained model to get an answer
*[prompt]: Everything sent to a model
*[Prompt]: Everything sent to a model
*[prompts]: Everything sent to a model
*[Prompts]: Everything sent to a model
*[context window]: The most tokens a model can consider at once
*[Context window]: The most tokens a model can consider at once
*[context windows]: The most tokens a model can consider at once
*[Context windows]: The most tokens a model can consider at once
*[weights]: The learned numbers that make up a model
*[Weights]: The learned numbers that make up a model
*[KV cache]: Saved intermediate results for earlier tokens so they are not recomputed
*[KV caches]: Saved intermediate results for earlier tokens so they are not recomputed
*[GPU]: A chip with thousands of small cores for parallel maths
*[GPUs]: A chip with thousands of small cores for parallel maths
*[VRAM]: The GPU's own fast memory
*[VRAMs]: The GPU's own fast memory
*[PCIe]: The connection between a GPU and the rest of the computer
*[PCIes]: The connection between a GPU and the rest of the computer
*[quantization]: Storing weights with fewer bits to save memory
*[Quantization]: Storing weights with fewer bits to save memory
*[quantizations]: Storing weights with fewer bits to save memory
*[Quantizations]: Storing weights with fewer bits to save memory
*[prefill]: The step where the model reads the prompt
*[Prefill]: The step where the model reads the prompt
*[prefills]: The step where the model reads the prompt
*[Prefills]: The step where the model reads the prompt
*[decode]: The step where the model writes tokens one by one
*[Decode]: The step where the model writes tokens one by one
*[decodes]: The step where the model writes tokens one by one
*[Decodes]: The step where the model writes tokens one by one
*[TTFT]: Time to first token: the wait before output starts
*[TTFTs]: Time to first token: the wait before output starts
*[batching]: Processing several requests together
*[Batching]: Processing several requests together
*[batchings]: Processing several requests together
*[Batchings]: Processing several requests together
*[vLLM]: A popular server for running language models efficiently
*[VLLM]: A popular server for running language models efficiently
*[vLLMs]: A popular server for running language models efficiently
*[VLLMs]: A popular server for running language models efficiently
*[Triton]: NVIDIA's model serving software
*[Tritons]: NVIDIA's model serving software
*[embedding]: A list of numbers representing meaning
*[Embedding]: A list of numbers representing meaning
*[embeddings]: A list of numbers representing meaning
*[Embeddings]: A list of numbers representing meaning
*[vector]: A list of numbers
*[Vector]: A list of numbers
*[vectors]: A list of numbers
*[Vectors]: A list of numbers
*[reranker]: A second, more careful model that reorders search results
*[Reranker]: A second, more careful model that reorders search results
*[rerankers]: A second, more careful model that reorders search results
*[Rerankers]: A second, more careful model that reorders search results
*[chunk]: A piece of a document stored for search
*[Chunk]: A piece of a document stored for search
*[chunks]: A piece of a document stored for search
*[Chunks]: A piece of a document stored for search
*[RAG]: Retrieval-augmented generation: search documents and give the results to the model
*[RAGs]: Retrieval-augmented generation: search documents and give the results to the model
*[agent]: A program that repeatedly asks a model what to do and does it
*[Agent]: A program that repeatedly asks a model what to do and does it
*[agents]: A program that repeatedly asks a model what to do and does it
*[Agents]: A program that repeatedly asks a model what to do and does it
*[MCP]: Model Context Protocol: a standard way to offer tools to agents
*[MCPs]: Model Context Protocol: a standard way to offer tools to agents
*[harness]: Everything around a model that lets it do real work
*[Harness]: Everything around a model that lets it do real work
*[distillation]: Training a small model to imitate a large one
*[Distillation]: Training a small model to imitate a large one
*[distillations]: Training a small model to imitate a large one
*[Distillations]: Training a small model to imitate a large one
*[HNSW]: A graph-shaped index for finding similar vectors quickly
*[HNSWs]: A graph-shaped index for finding similar vectors quickly
*[CUDA]: NVIDIA's software for running programs on its GPUs
*[CUDAs]: NVIDIA's software for running programs on its GPUs
*[ANN]: Approximate nearest neighbour: fast, nearly exact similarity search
*[ANNs]: Approximate nearest neighbour: fast, nearly exact similarity search
*[ACL]: Access control list: who may access what
*[ACLs]: Access control list: who may access what
*[AKS]: Azure's managed Kubernetes service
*[AKSs]: Azure's managed Kubernetes service
*[EKS]: Amazon's managed Kubernetes service
*[EKSs]: Amazon's managed Kubernetes service
*[GKE]: Google's managed Kubernetes service
*[GKEs]: Google's managed Kubernetes service
*[AS-path]: The list of networks a BGP route passes through; shorter is usually preferred
*[AS-paths]: The list of networks a BGP route passes through; shorter is usually preferred
*[AWQ]: A method for quantizing model weights to fewer bits
*[AWQs]: A method for quantizing model weights to fewer bits
*[GPTQ]: A method for quantizing model weights to fewer bits
*[GPTQs]: A method for quantizing model weights to fewer bits
*[BM25]: A classic keyword-ranking formula used by search engines
*[BM25s]: A classic keyword-ranking formula used by search engines
*[BestEffort]: A pod with no requests or limits; first to be evicted when a node runs short
*[BestEfforts]: A pod with no requests or limits; first to be evicted when a node runs short
*[CAP]: The theorem that during a network partition you choose consistency or availability
*[CAPs]: The theorem that during a network partition you choose consistency or availability
*[CD]: Continuous delivery: automatically releasing changes that pass tests
*[CDs]: Continuous delivery: automatically releasing changes that pass tests
*[CID]: Connection ID, used by QUIC to recognise a connection
*[CIDs]: Connection ID, used by QUIC to recognise a connection
*[CLI]: Command line interface: a program you use by typing commands
*[CLIs]: Command line interface: a program you use by typing commands
*[CNI]: Container network interface: the plug-in that gives pods their network
*[CNIs]: Container network interface: the plug-in that gives pods their network
*[CRI]: Container runtime interface: how the kubelet talks to the software that runs containers
*[CRIs]: Container runtime interface: how the kubelet talks to the software that runs containers
*[CSI]: Container storage interface: the plug-in standard for storage in Kubernetes
*[CSIs]: Container storage interface: the plug-in standard for storage in Kubernetes
*[CONCURRENTLY]: A Postgres option that builds an index without blocking writes
*[CONCURRENTLYs]: A Postgres option that builds an index without blocking writes
*[CONNECT]: The HTTP method that asks a proxy to open a tunnel to another server
*[CONNECTs]: The HTTP method that asks a proxy to open a tunnel to another server
*[CPU]: The computer's general-purpose processor
*[CPUs]: The computer's general-purpose processor
*[CoreDNS]: The DNS server inside a Kubernetes cluster
*[CoreDNSs]: The DNS server inside a Kubernetes cluster
*[DCGM]: NVIDIA's tool for monitoring GPU health and usage
*[DCGMs]: NVIDIA's tool for monitoring GPU health and usage
*[DiskPressure]: A node condition meaning it is running low on disk, which leads to evictions
*[DiskPressures]: A node condition meaning it is running low on disk, which leads to evictions
*[ECMP]: Spreading traffic across several network paths of equal cost
*[ECMPs]: Spreading traffic across several network paths of equal cost
*[ETag]: A version label on a web response, used to check whether a cached copy is current
*[ETags]: A version label on a web response, used to check whether a cached copy is current
*[EXPLAIN]: The SQL command that shows how a query will be run
*[EXPLAINs]: The SQL command that shows how a query will be run
*[EndpointSlices]: Kubernetes' lists of the pod addresses behind a Service
*[GDPR]: European law on personal data
*[GDPRs]: European law on personal data
*[GSO/GRO]: Kernel features that handle many network packets in one batch
*[GSO/GROs]: Kernel features that handle many network packets in one batch
*[GiB]: Gibibyte, about 1.07 billion bytes
*[GiBs]: Gibibyte, about 1.07 billion bytes
*[GB]: Gigabyte, about a billion bytes
*[GBs]: Gigabyte, about a billion bytes
*[MB]: Megabyte, about a million bytes
*[MBs]: Megabyte, about a million bytes
*[KB]: Kilobyte, about a thousand bytes
*[KBs]: Kilobyte, about a thousand bytes
*[GitOps]: Keeping the wanted state in Git and having a tool apply it automatically
*[HA]: High availability: designed to keep working when a part fails
*[HAs]: High availability: designed to keep working when a part fails
*[HoL]: Head of line: one stuck item blocking those behind it
*[HoLs]: Head of line: one stuck item blocking those behind it
*[IAM]: Identity and access management: a cloud's permission system
*[IAMs]: Identity and access management: a cloud's permission system
*[IVF]: A vector index that searches only the most promising clusters
*[IVFs]: A vector index that searches only the most promising clusters
*[KL]: Kullback-Leibler divergence: a measure of how different two probability lists are
*[KLs]: Kullback-Leibler divergence: a measure of how different two probability lists are
*[LSM]: Linux security module, such as AppArmor or SELinux, that restricts what processes may do
*[LSMs]: Linux security module, such as AppArmor or SELinux, that restricts what processes may do
*[LeaderWorkerSet]: A Kubernetes object that manages a group of pods as one unit
*[LeaderWorkerSets]: A Kubernetes object that manages a group of pods as one unit
*[MIG]: Splitting one NVIDIA GPU into several isolated smaller ones
*[MIGs]: Splitting one NVIDIA GPU into several isolated smaller ones
*[vGPU]: A virtual GPU: one physical GPU shared between virtual machines
*[VGPU]: A virtual GPU: one physical GPU shared between virtual machines
*[vGPUs]: A virtual GPU: one physical GPU shared between virtual machines
*[VGPUs]: A virtual GPU: one physical GPU shared between virtual machines
*[VFIO/passthrough]: Handing a physical device directly to a virtual machine
*[VFIO/passthroughs]: Handing a physical device directly to a virtual machine
*[MITM]: Man in the middle: a party that reads or changes traffic between two others
*[MITMs]: Man in the middle: a party that reads or changes traffic between two others
*[MRR]: Mean reciprocal rank: how high the first relevant result appears
*[MRRs]: Mean reciprocal rank: how high the first relevant result appears
*[NDCG]: A score for whether relevant results are ranked near the top
*[NDCGs]: A score for whether relevant results are ranked near the top
*[MVCC]: Multi-version concurrency control: readers see a consistent version while others write
*[MVCCs]: Multi-version concurrency control: readers see a consistent version while others write
*[NCCL]: NVIDIA's library for GPUs to exchange data
*[NCCLs]: NVIDIA's library for GPUs to exchange data
*[NIC]: Network interface card
*[NICs]: Network interface card
*[OAuth]: A standard way to grant a program limited access without giving it your password
*[OAuths]: A standard way to grant a program limited access without giving it your password
*[OOMKilled]: Kubernetes or Docker reporting that a container was killed for using too much memory
*[OOMKilleds]: Kubernetes or Docker reporting that a container was killed for using too much memory
*[OOM]: Out of memory
*[OOMs]: Out of memory
*[PACELC]: An extension of CAP: even without partitions you trade latency against consistency
*[PACELCs]: An extension of CAP: even without partitions you trade latency against consistency
*[PID]: Process ID
*[PIDs]: Process ID
*[PII]: Personally identifiable information
*[PIIs]: Personally identifiable information
*[PITR]: Point-in-time recovery: restoring a database to a chosen moment
*[PITRs]: Point-in-time recovery: restoring a database to a chosen moment
*[PP]: Pipeline parallelism: splitting a model's layers across GPUs
*[PPs]: Pipeline parallelism: splitting a model's layers across GPUs
*[TP]: Tensor parallelism: splitting every layer across GPUs
*[TPs]: Tensor parallelism: splitting every layer across GPUs
*[PV]: PersistentVolume: disk that outlives a pod
*[PVs]: PersistentVolume: disk that outlives a pod
*[PoP]: Point of presence: one of a provider's locations
*[PoPs]: Point of presence: one of a provider's locations
*[QoS]: Quality of service: how delivery or priority is guaranteed
*[QoSs]: Quality of service: how delivery or priority is guaranteed
*[REST]: A common style of web API
*[RESTs]: A common style of web API
*[RAM]: The computer's main memory
*[RAMs]: The computer's main memory
*[RNG/entropy]: The source of random numbers, used for keys
*[RNG/entropys]: The source of random numbers, used for keys
*[RunPodSandbox]: The runtime call that creates a pod's shared environment
*[RunPodSandboxs]: The runtime call that creates a pod's shared environment
*[SIGKILL]: The signal that ends a process immediately
*[SIGKILLs]: The signal that ends a process immediately
*[SIGTERM]: The signal politely asking a process to stop
*[SIGTERMs]: The signal politely asking a process to stop
*[SIGSEGV]: The signal for an invalid memory access
*[SIGSEGVs]: The signal for an invalid memory access
*[SKU]: A specific hardware or product variant
*[SKUs]: A specific hardware or product variant
*[SMS]: Text message
*[SMSs]: Text message
*[SNATed]: Had its source address rewritten by NAT
*[SNATeds]: Had its source address rewritten by NAT
*[SNI]: The part of a TLS handshake naming the site being visited
*[SNIs]: The part of a TLS handshake naming the site being visited
*[SHA512]: A hash function
*[SHA512s]: A hash function
*[SQL]: The language for querying databases
*[SQLs]: The language for querying databases
*[SaaS]: Software as a service: software you use over the internet
*[SaaSs]: Software as a service: software you use over the internet
*[StatefulSet]: A Kubernetes object for pods that need stable names and their own disks
*[StatefulSets]: A Kubernetes object for pods that need stable names and their own disks
*[TensorRT]: NVIDIA's software for running models faster
*[TensorRTs]: NVIDIA's software for running models faster
*[TokenReview]: The Kubernetes call that checks whether a token is genuine
*[TokenReviews]: The Kubernetes call that checks whether a token is genuine
*[mTLS]: TLS where both sides prove their identity
*[MTLS]: TLS where both sides prove their identity
*[mTLSs]: TLS where both sides prove their identity
*[MTLSs]: TLS where both sides prove their identity
*[UUIDv4]: A random 128-bit identifier
*[UUIDv4s]: A random 128-bit identifier
*[URL]: A web address
*[URLs]: A web address
*[VMM]: Virtual machine monitor: the program that runs a virtual machine
*[VMMs]: Virtual machine monitor: the program that runs a virtual machine
*[VM]: Virtual machine
*[VMs]: Virtual machine
*[VOLUME]: A Dockerfile instruction declaring storage kept outside the container
*[VOLUMEs]: A Dockerfile instruction declaring storage kept outside the container
*[VolumeSnapshots]: Kubernetes objects that take point-in-time copies of disks
*[EAGLE-style]: A speculative decoding method that drafts using the large model's internal features
*[EAGLE-styles]: A speculative decoding method that drafts using the large model's internal features
*[cuBLAS]: NVIDIA's library of fast matrix maths
*[CuBLAS]: NVIDIA's library of fast matrix maths
*[cuBLASs]: NVIDIA's library of fast matrix maths
*[CuBLASs]: NVIDIA's library of fast matrix maths
*[cuDNN]: NVIDIA's library of fast neural network operations
*[CuDNN]: NVIDIA's library of fast neural network operations
*[cuDNNs]: NVIDIA's library of fast neural network operations
*[CuDNNs]: NVIDIA's library of fast neural network operations
*[emptyDir]: Temporary pod storage deleted with the pod
*[EmptyDir]: Temporary pod storage deleted with the pod
*[emptyDirs]: Temporary pod storage deleted with the pod
*[EmptyDirs]: Temporary pod storage deleted with the pod
*[hostPath]: A volume that exposes a folder of the node to a pod
*[HostPath]: A volume that exposes a folder of the node to a pod
*[hostPaths]: A volume that exposes a folder of the node to a pod
*[HostPaths]: A volume that exposes a folder of the node to a pod
*[minAvailable]: The number of pods a disruption budget insists on keeping up
*[MinAvailable]: The number of pods a disruption budget insists on keeping up
*[minAvailables]: The number of pods a disruption budget insists on keeping up
*[MinAvailables]: The number of pods a disruption budget insists on keeping up
*[maxSurge]: How many extra pods a rollout may create
*[MaxSurge]: How many extra pods a rollout may create
*[maxSurges]: How many extra pods a rollout may create
*[MaxSurges]: How many extra pods a rollout may create
*[maxUnavailable]: How many pods a rollout may take down at once
*[MaxUnavailable]: How many pods a rollout may take down at once
*[maxUnavailables]: How many pods a rollout may take down at once
*[MaxUnavailables]: How many pods a rollout may take down at once
