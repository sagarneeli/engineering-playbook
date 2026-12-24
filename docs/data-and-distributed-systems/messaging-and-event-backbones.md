# Messaging and Event Backbones

## Kafka vs RabbitMQ: log retention and replay vs. consume-and-delete queues

- **Source:** [Kafka or RabbitMQ? A System Design Interview Classic](https://www.youtube.com/shorts/fq-hphwNv18)
- **Source Claims:** An order service hands off warehouse, email and analytics work to a broker. RabbitMQ uses one queue per consumer service and deletes a message once acked, retries on worker failure and dead-letters after repeated failures. Kafka appends to a topic, keeps data (default at least 7 days), and each consumer tracks its own offset, so after a bug you can rewind an offset and reprocess. Use RabbitMQ for fire-and-forget tasks like OTPs, Kafka when you need event history and replay.

**Under-the-Hood Mechanics** *(elaboration)*

- Kafka: partitioned append-only log on disk, sequential writes plus page cache and zero-copy `sendfile` reads. Ordering is guaranteed *per partition*. Consumer groups assign partitions to consumers, and offsets are committed to `__consumer_offsets`. Throughput scales with partitions, but consumers within a group cap at the partition count.
- RabbitMQ: broker-side queues with per-message acks, prefetch (QoS), exchanges and routing keys, TTL and dead-letter exchanges. Quorum queues (Raft) give durability, and streams add log-like behaviour. Delivery is push, so a slow consumer with high prefetch hoards messages.
- Delivery semantics: both are at-least-once by default, so consumers must be idempotent. Kafka offers exactly-once only within Kafka (idempotent producer plus transactions), not across external side effects such as sending email.
- Failure modes: Kafka rebalance storms (a stop-the-world pause per group change), consumer lag, hot partitions from skewed keys, and retention deleting data before a slow consumer reads it. RabbitMQ memory and disk alarms that block publishers, unbounded queue growth, and redelivery loops (poison messages).

**AI / Applied AI Production Mapping**

- Ingestion for RAG: document-change events to chunk, embed and upsert. Kafka's replay lets you **re-embed** the whole corpus after an embedding-model upgrade by resetting offsets, instead of re-crawling sources.
- Inference request buffering and async jobs (batch scoring, long generations, agent tool calls): a work queue (RabbitMQ or Kafka with partitioned consumers) smooths bursts and decouples from GPU capacity. Backpressure becomes queue depth and age, which also drives autoscaling (KEDA on lag).
- Training and eval data pipelines, feedback and trace logging: Kafka as the durable log feeding feature stores, evals and fine-tuning sets.
- Ordering matters for conversational state: key by conversation ID so turns for one session hit one partition.
- Per-message variable cost (a 200-token vs 50k-token job) breaks "messages per consumer" capacity planning. Prefetch of 1 (or cost-aware routing) prevents one GPU worker from hoarding.

**Diagram**
```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  ORD["① Fulfillment service: order confirmed"]
  subgraph K["Kafka: topic orders, 6 partitions"]
    direction TB
    P0["② append to partition by key order_id, retained 7d"]
    OFF1["③ email group offset 500"]
    OFF2["③ analytics group offset 420"]
    OFF3["③ re-embed group offset 0 replay"]
  end
  subgraph R["RabbitMQ: exchange to 3 queues"]
    direction TB
    EX["② exchange routes copies"]
    QW["queue warehouse"]
    QE["queue email"]
    QA["queue analytics"]
    DLX["dead-letter queue after N retries"]
  end
  MAIL["Email service bug for 1h"]
  ORD --> P0
  ORD --> EX
  P0 --> OFF1
  P0 --> OFF2
  P0 --> OFF3
  EX --> QW
  EX --> QE
  EX --> QA
  QE -->|"④ ack then DELETE: bad emails unrecoverable"| MAIL
  QE -.->|"worker fails repeatedly"| DLX
  OFF1 -->|"⑤ fix bug, reset offset back 1h, reprocess"| MAIL
  classDef ctrl fill:#dbeafe,stroke:#3b82f6,color:#111
  classDef data fill:#dcfce7,stroke:#22c55e,color:#111
  classDef err fill:#fee2e2,stroke:#ef4444,color:#111
  class ORD,EX ctrl
  class P0,OFF1,OFF2,OFF3,QW,QE,QA data
  class MAIL,DLX err
```

**Production Config / Debugging**
```bash
# Kafka: lag per group, then replay one group by time without touching others
kafka-consumer-groups.sh --bootstrap-server $B --describe --group email-svc
kafka-consumer-groups.sh --bootstrap-server $B --group email-svc --topic orders \
  --reset-offsets --to-datetime 2026-12-18T04:00:00.000 --dry-run    # replace with --execute after review
# RabbitMQ: queue depth, unacked, consumers, and DLQ growth
rabbitmqctl list_queues name messages_ready messages_unacknowledged consumers
rabbitmqctl list_queues name messages | grep -i dead
```
```yaml
# KEDA: scale GPU embedding workers on Kafka lag (not CPU)
triggers:
- type: kafka
  metadata: { bootstrapServers: kafka:9092, consumerGroup: embedder, topic: doc-changes, lagThreshold: "500" }
```

**Staff-Level Trade-Offs and Pitfalls**

- Replayability vs. cost: Kafka retention is disk plus cluster ops. Compact topics or tier to object storage for long retention.
- Per-message routing, priorities, TTLs and request/reply are native to RabbitMQ and awkward in Kafka. Kafka's "queue" semantics (no per-message ack or priority) bite mixed-cost AI jobs. Newer Kafka share groups narrow this gap, so verify your version.
- Replay is not free of side effects: reprocessing an hour of orders re-sends emails to customers who already got good ones. You need idempotent consumers or suppression keys.
- Partition count is hard to shrink and caps parallelism. Choose it from target consumer count and key cardinality.
- PII in a retained log conflicts with deletion requirements (GDPR). Plan encryption-by-key or compaction.

## Quiz

1. Embedding model v2 ships. Your corpus is 400M chunks sourced from documents that are partly gone from the origin. Design the re-embedding pipeline and say why the broker choice matters.
2. Your GPU summarization workers consume from RabbitMQ with prefetch 50. Jobs vary from 2 s to 90 s. p99 latency is awful while average GPU utilisation is 55%. Diagnose and fix.
3. A bug in the email consumer sent wrong emails for 1 hour. You rewind the Kafka offset and customers now get duplicate emails. What was missing, and what do you do before replaying the next incident?

??? success "Answer key (try the quiz first)"

    1. Use Kafka (or any durable log) as the system of record for chunk events: reset a new consumer group to offset 0 and re-embed, writing to a **new index** (versioned by embedding model ID) while the old one serves; cut over after a retrieval eval. Because origin documents are partly gone, retained or compacted events (or the raw store) are the only source, which is why a delete-on-ack queue fails. Throttle by GPU budget and track lag. Runner-up RabbitMQ has nothing left to replay after acks.
    2. Prefetch 50 lets one worker hoard messages, so a worker stuck on 90 s jobs holds 49 others that idle workers could run (head-of-line blocking at the consumer). Set prefetch to 1 (or tiny), split queues by expected cost class, and autoscale on queue age. Raising worker count doesn't help while messages sit in a busy worker's buffer.
    3. The consumer wasn't idempotent and no dedup or suppression key existed. Before the next replay: key each side effect on (order_id, template, version), record sends in a store the consumer checks, or replay in "dry-run" mode first. Kafka gave you the ability to replay, not the safety to do it.
