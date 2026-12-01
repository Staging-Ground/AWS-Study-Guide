# Module 6 — Decoupling & Event-Driven Architecture

**Covers:** `[SAA heavy]` + `[CloudOps selected event automation]` · **Est. time:** 4–5 hrs
**Diagrams:**
- [Messaging & Integration Selection](https://lucid.app/lucidchart/5832be8d-75c0-454c-aae7-2f079b67f748/edit)
- [Three Decoupling Patterns](https://lucid.app/lucidchart/abe9a0b9-b2e1-4567-ba14-02aee3461812/edit)

---

## 1. Why decouple

The exam describes tight coupling through its symptoms, and you're expected to recognize them:

- "When the processing service is down, the web tier fails too"
- "Traffic spikes overwhelm the backend"
- "The user waits while a long job completes"
- "Adding a new consumer requires changing the producer"

Every one of these is answered by putting a **queue, topic, or stream** between the components. Decoupling is a **Reliability** pillar tactic as much as a scalability one — it converts a synchronous dependency into an asynchronous one so a failure downstream doesn't propagate upstream.

---

## 2. SQS

A **work queue**: a message is consumed by one worker and then deleted. It's gone.

### Standard vs. FIFO

| | Standard | FIFO |
|---|---|---|
| Throughput | Effectively unlimited | 300 msg/s per message group (3,000 with batching); far higher with high-throughput mode |
| Ordering | Best-effort | **Strictly preserved** within a message group |
| Delivery | **At-least-once** (duplicates possible) | **Exactly-once** |
| Queue name | any | must end in `.fifo` |

**Standard is the default answer.** FIFO only wins when the scenario explicitly requires ordering or no duplicates — "commands must be processed in the order received," "duplicate transactions are unacceptable." Note the cost: FIFO trades throughput for those guarantees.

### Mechanics you need cold

- **Visibility timeout** — how long a message is hidden after a worker receives it. If the worker doesn't delete it in time, the message reappears and **gets processed twice**. "Messages are being processed more than once" → **increase the visibility timeout** (or extend it in code with `ChangeMessageVisibility`).
- **Long polling** — waits up to 20 seconds for a message rather than returning empty immediately. Reduces cost and empty responses. Nearly always the right setting.
- **Dead-letter queue** — after N failed receives, the message moves to a DLQ. This is the answer to "one bad message keeps blocking the queue" and "how do we inspect failures."
- **Message retention** — 4 days default, **14 days maximum**.
- **Delay queues** — postpone delivery of new messages up to 15 minutes.
- **Message size** — 256 KB. Larger payloads go in S3 with a pointer in the message (the *extended client* pattern).

### Scaling workers on queue depth

Auto Scaling on CPU is wrong for queue consumers — a worker waiting on I/O shows low CPU while the backlog grows. Scale on **`ApproximateNumberOfMessagesVisible`**, or better, the backlog-per-instance metric. This appears as a distractor pair frequently.

---

## 3. SNS

**Pub/sub push.** One message, many subscribers, delivered simultaneously.

- Subscribers: **SQS, Lambda, HTTP/S endpoints, email, SMS, mobile push, Amazon Data Firehose**
- **Message filtering** — subscribers apply filter policies so they only receive relevant messages
- **FIFO topics** exist, and can only deliver to SQS FIFO queues
- **Fanout** is the canonical pattern (see below)

**SNS pushes; SQS pulls.** That's the one-line distinction. SNS has no persistence of its own — if a subscriber is unavailable, SNS retries and can eventually give up.

### The fanout pattern — recognize the shape

**SNS topic → multiple SQS queues → one consumer per queue.**

Why not subscribe consumers directly to SNS? Because the queue gives each consumer a **durable buffer**. A consumer can be offline for hours and lose nothing, process at its own pace, and be added later without touching the publisher. This exact topology is a named correct answer on the exam.

### Amazon SES — application email `[CloudOps]`

**Amazon Simple Email Service (SES)** sends transactional and marketing email from applications (order confirmations, password resets), and can also receive email. It is on the SOA-C03 in-scope list. Do not confuse it with SNS's email subscriptions: SNS email is for simple notifications to subscribed addresses, while SES is for application-generated mail at scale, with templates, custom domains and deliverability controls.

What CloudOps questions test:

- **Reputation monitoring.** SES publishes **bounce and complaint rates** as CloudWatch metrics. High rates can get the account's sending reviewed or paused, so alarm on them (through SNS) well before the thresholds.
- **Configuration sets and event destinations.** Send per-message events (send, delivery, bounce, complaint, open, click) to CloudWatch, Data Firehose, EventBridge or SNS for analysis.
- **Sandbox.** New accounts start in the SES sandbox, which can only send to verified addresses with low limits. "Emails to customers are rejected in a new account" → request production access.
- **Authentication.** Verify the domain and set up DKIM (and SPF/DMARC) so mail is accepted.

---

## 4. EventBridge

An **event bus with content-based routing**. Think of it as SNS with a rules engine and a much wider set of sources.

What it adds over SNS:
- **Rules matching on event content**, not just attributes
- **Sources beyond your own code** — AWS service events (EC2 state changes, S3 uploads, CodePipeline stages) and **third-party SaaS partners** (Zendesk, Datadog, Shopify)
- **Schema registry** and discovery
- **Scheduled events** — cron-like, the modern replacement for CloudWatch Events rules
- **Archive and replay** of events
- **Custom and partner event buses** alongside the default

**SNS vs. EventBridge tells:** "SaaS integration," "complex filtering rules," "react to an AWS service event," "run on a schedule" → **EventBridge**. "High-throughput simple fanout to many subscribers, lowest latency" → **SNS**.

### Troubleshoot EventBridge rules

When an expected event does not reach a target, check the path in order:

1. Confirm the event was sent to the expected **event bus** and has the source/detail type the rule expects.
2. Verify the rule is **enabled** and its event pattern matches the event's actual JSON fields and values.
3. Check that the target is configured correctly and that EventBridge has permission to invoke it.
4. Review rule/target metrics, retry behavior, and any configured dead-letter queue; then test with a representative event.

Do not treat a matching rule pattern as proof of delivery: target permissions, retries, and target errors are separate failure points.

---

## 5. Kinesis

A **stream**: data persists for a retention period, multiple independent consumers each read it at their own pace, and any consumer can **replay** from an earlier point.

### The family

| Service | What it does | Tell |
|---|---|---|
| **Data Streams** | Shard-based real-time stream with custom consumers | "custom processing," "multiple consumers," "replay" |
| **Data Firehose** | Fully managed **delivery** to S3, Redshift, OpenSearch, Splunk | "no custom code," "just load it into S3," "near real-time" |
| **Managed Service for Apache Flink** | SQL/Flink analytics over streams | "real-time aggregation and analytics on the stream" |
| **Video Streams** | Media ingestion | Video |

Amazon Data Firehose was called Kinesis Data Firehose until 2024, and older questions use that name.

**Data Streams vs. Firehose** is the pair most often tested. Firehose is **near real-time** (buffered, typically 60 seconds minimum), fully managed, auto-scaling, with no shard management and no replay. Data Streams is **real-time**, you manage shards, and records are retained and replayable. "Simplest way to load streaming data into S3" → **Firehose**.

### Mechanics

- **Shards** determine throughput (1 MB/s or 1,000 records/s in, 2 MB/s out per shard). Scaling means adding shards.
- **Partition key** determines which shard a record lands on — same key, same shard, which is what **preserves ordering per key**. A poorly distributed key creates a hot shard, exactly like DynamoDB.
- **Retention** — 1 day default, up to **365 days**.
- **Enhanced fan-out** gives each consumer its own dedicated 2 MB/s rather than sharing.

### SQS vs. Kinesis — the distinction that carries the module

| | SQS | Kinesis |
|---|---|---|
| Model | Work queue | Data stream |
| After consumption | **Deleted** | **Retained** for the retention period |
| Consumers | One per message | **Many, independently** |
| Replay | **No** | **Yes** |
| Ordering | FIFO queues only | Per partition key |
| Scaling | Automatic, invisible | **You manage shards** |

**If a question mentions replay, or several teams needing the same data, it's Kinesis.** If it describes distributing work among workers, it's SQS.

---

## 6. Amazon MQ

Managed **ActiveMQ** or **RabbitMQ**. It exists for one reason on the exam: **migrating an existing application that already speaks JMS, AMQP, MQTT, STOMP, or OpenWire.** Rewriting it to use SQS/SNS would be the "right" cloud-native answer but isn't what a lift-and-shift question is asking. "Existing message broker protocols" → **Amazon MQ**.

---

## 7. Step Functions

**Orchestration** — a visual state machine coordinating multiple services with branching, parallel execution, retries, error handling, and wait states.

| | Standard workflows | Express workflows |
|---|---|---|
| Duration | Up to **1 year** | Up to **5 minutes** |
| Execution model | Exactly-once | At-least-once |
| Rate | Lower | **Very high** (100,000+/sec) |
| Use for | Long-running business processes, human approval steps | High-volume event processing, short workflows |

**Step Functions vs. chaining Lambdas directly:** chaining hides the workflow inside code, makes error handling manual, and offers no visibility. Step Functions externalizes it — "coordinate multiple Lambda functions with retries and error handling," "visualize the workflow," "human approval step" → **Step Functions**.

**Orchestration vs. choreography** is worth understanding conceptually: Step Functions is orchestration (a central coordinator directs the flow); EventBridge/SNS is choreography (components react to events independently, no coordinator).

---

## 8. API Gateway

The front door for serverless and microservice APIs.

| Type | Use for |
|---|---|
| **REST API** | Full feature set — API keys, request validation, caching, usage plans, WAF |
| **HTTP API** | Lower cost, lower latency, fewer features. The default for simple proxying to Lambda |
| **WebSocket API** | Bidirectional, persistent connections — chat, live dashboards, multiplayer |

Features that show up in scenarios: **throttling and usage plans** (protect the backend), **caching** (reduce backend calls), **authorizers** (Lambda authorizers, Cognito user pools, IAM), **stages** for dev/prod, and **request/response transformation**.

"Protect a backend from being overwhelmed by clients" → API Gateway throttling. "Reduce repeated identical calls to the backend" → API Gateway caching.

---

## 9. Discriminators — quick recall

| If the scenario says… | The answer is… |
|---|---|
| Distribute work among workers, each item once | **SQS Standard** |
| Order must be preserved / no duplicates | **SQS FIFO** |
| Messages processed more than once | **Increase visibility timeout** |
| One bad message blocking the queue | **Dead-letter queue** |
| Reduce empty receives and cost | **Long polling** |
| Scale workers to match backlog | **Scale on queue depth, not CPU** |
| One event, many subscribers, immediately | **SNS** |
| Each consumer needs its own durable buffer | **SNS → SQS fanout** |
| React to an AWS service event or SaaS source | **EventBridge** |
| Complex content-based routing rules | **EventBridge** |
| Run something on a cron schedule | **EventBridge scheduled rule** |
| Multiple teams consume the same data independently | **Kinesis Data Streams** |
| Must be able to replay data after a bug fix | **Kinesis Data Streams** |
| Simplest way to load streaming data into S3 | **Amazon Data Firehose** (formerly Kinesis Data Firehose) |
| Application sends order-confirmation email at scale | **Amazon SES** |
| Existing JMS / AMQP / MQTT application | **Amazon MQ** |
| Coordinate multi-step workflow with retries | **Step Functions** |
| Workflow includes a human approval step | **Step Functions Standard** |
| Very high volume, sub-5-minute workflows | **Step Functions Express** |
| Protect a backend from client overload | **API Gateway throttling** |
| Payload larger than 256 KB | **S3 + pointer in the message** |

---

## 10. Scenario drills

---

**Q1.** An ecommerce platform publishes order events. Three teams — billing, shipping, and analytics — each need to process every order independently. Any team's service may be offline for maintenance without losing events. What architecture should be used?

- **A.** Three separate SQS queues, with the order service writing to each
- **B.** An SNS topic with the three services subscribed directly via HTTP endpoints
- **C.** An SQS queue that all three services poll
- **D.** An SNS topic with three SQS queues subscribed, one per service

<details><summary>Answer</summary>

**D.** The fanout pattern. SNS delivers each event to all three queues; each queue durably buffers for its own consumer, so a service can be offline and catch up later.

- **A** — works functionally, but the producer now knows about every consumer. Adding a fourth team requires changing the order service, which is the coupling we're trying to remove.
- **B** — direct HTTP subscriptions have no durability. If a service is down, SNS retries and eventually drops the message.
- **C** — a single shared queue means the first consumer to read a message **deletes** it. The other two teams never see it.

**Pattern:** "each consumer needs every message" plus "must tolerate a consumer being down" is SNS + SQS fanout. Recognize the shape.
</details>

---

**Q2.** Messages in an SQS queue are occasionally processed twice. Workers take about 90 seconds to process a message. What is the most likely cause?

- **A.** The queue is a FIFO queue
- **B.** The visibility timeout is shorter than the processing time
- **C.** The message retention period is too short
- **D.** Long polling is disabled

<details><summary>Answer</summary>

**B.** If the visibility timeout is under 90 seconds, the message becomes visible again while the first worker is still processing it, and a second worker picks it up.

- **A** — FIFO queues provide exactly-once processing; being FIFO would *prevent* this symptom, not cause it.
- **C** — a short retention period causes messages to be **deleted** unprocessed, not processed twice.
- **D** — long polling affects how receive calls wait for messages. It has nothing to do with duplicate delivery.

**Pattern:** "processed more than once" plus a known processing duration is always the visibility timeout. Set it above the worst-case processing time.
</details>

---

**Q3.** A company ingests clickstream data. A real-time dashboard, a fraud detection function, and an archival process all need the same records. After a bug is fixed in the fraud detector, it must reprocess the last 48 hours. What should be used?

- **A.** Kinesis Data Firehose delivering to three destinations
- **B.** Amazon SNS with three subscribers
- **C.** Kinesis Data Streams with a 7-day retention period
- **D.** Amazon SQS with three consumer groups

<details><summary>Answer</summary>

**C.** Data Streams retains records for the configured period, lets each consumer read independently at its own position, and supports replaying from an earlier point in the stream.

- **A** — Firehose is a delivery pipeline with no retention or replay; consumers don't read from it independently.
- **B** — SNS delivers once and doesn't retain anything. Nothing to reprocess.
- **D** — SQS has no concept of consumer groups, and consumed messages are deleted. Replay is impossible.

**Pattern:** the word **replay** is the Kinesis Data Streams signature, and it eliminates SQS, SNS, and Firehose in one stroke.
</details>

---

**Q4.** An application must run a series of steps: validate an order, charge a card, reserve inventory, and if inventory fails, refund the charge. The team needs visibility into where each order is in the process and automatic retries on transient failures. What should be used?

- **A.** AWS Step Functions
- **B.** Chain Lambda functions, each invoking the next
- **C.** An SQS queue per step
- **D.** SNS with a subscriber per step

<details><summary>Answer</summary>

**A.** Step Functions expresses the sequence, branching, compensation logic (the refund), and retry behavior as a visual state machine with per-execution visibility.

- **B** — chaining buries the workflow in code. Retries and compensation must be hand-written, and there is no view of where an execution sits.
- **C** — queues decouple steps but provide no orchestration, no branching, and no rollback logic.
- **D** — SNS fans out in parallel. It cannot express a sequence with conditional compensation.

**Pattern:** "multiple steps," "retries," "visibility," or "if X fails then undo Y" → Step Functions. Sequence plus error handling is the giveaway.
</details>

---

**Q5.** A company wants to deliver streaming log data into an S3 data lake with the least operational effort. No transformation or custom processing is required. What should be used?

- **A.** Kinesis Data Streams with a Lambda consumer writing to S3
- **B.** SQS with workers writing to S3
- **C.** Kinesis Data Firehose with S3 as the destination
- **D.** Direct `PutObject` calls from each producer

<details><summary>Answer</summary>

**C.** Firehose is purpose-built for this: fully managed, auto-scaling, no shards to manage, buffers and writes to S3 with optional compression.

- **A** — works, but you now manage shard count and a Lambda consumer. That's more operational effort than the question permits.
- **B** — SQS plus custom workers is even more to build and run, and SQS isn't designed for high-volume streaming ingestion.
- **D** — thousands of small objects, no buffering, and no delivery guarantees. It also creates an S3 request-cost problem.

**Pattern:** "least operational effort" plus "load streaming data into a destination" with no processing is Firehose's exact purpose.
</details>

---

**Q6.** An Auto Scaling group of workers processes messages from an SQS queue. During traffic spikes the backlog grows, but the ASG does not scale out because CPU utilization stays low. What should be changed?

- **A.** Switch the queue to FIFO
- **B.** Scale on the `ApproximateNumberOfMessagesVisible` metric instead
- **C.** Lower the CPU threshold on the scaling policy
- **D.** Increase the message retention period

<details><summary>Answer</summary>

**B.** Queue depth reflects actual demand. Workers waiting on I/O show low CPU while the backlog grows, so CPU is the wrong signal entirely.

- **A** — FIFO changes ordering guarantees and actually *reduces* throughput. It doesn't affect scaling behavior.
- **C** — lowering the threshold makes a bad metric slightly more sensitive. It will also cause spurious scaling when CPU blips for unrelated reasons.
- **D** — longer retention means messages survive longer in the backlog. It doesn't get them processed.

**Pattern:** for queue consumers, scale on backlog. This bridges Module 3's ASG material with messaging, and the exam likes that crossover.
</details>

---

**Q7.** A company is migrating an on-premises application that uses Apache ActiveMQ with JMS. Management wants minimal application code changes. What should be used?

- **A.** Amazon Kinesis Data Streams
- **B.** Amazon SNS
- **C.** Amazon SQS
- **D.** Amazon MQ

<details><summary>Answer</summary>

**D.** Amazon MQ runs managed ActiveMQ and speaks JMS natively, so the application connects with its existing code and configuration.

- **A** — Kinesis is a streaming service with an entirely different programming model.
- **B** — same problem, and SNS is pub/sub rather than a queue broker.
- **C** — SQS uses a proprietary AWS API. Migrating would require rewriting all messaging code, contradicting "minimal changes."

**Pattern:** any named industry protocol — JMS, AMQP, MQTT, STOMP — plus "minimal code changes" means Amazon MQ. Without that constraint, SQS/SNS would be the better cloud-native answer.
</details>

---

**Q8.** A retail application must react whenever an object is uploaded to S3, an EC2 instance changes state, or a Datadog alert fires — routing each to different targets based on the event's contents. What should be used?

- **A.** Amazon EventBridge with rules
- **B.** Amazon SNS with message filtering
- **C.** AWS Step Functions
- **D.** Amazon SQS with multiple queues

<details><summary>Answer</summary>

**A.** EventBridge natively ingests AWS service events and third-party SaaS partner events, and routes on event content through rules.

- **B** — SNS filters on message *attributes* the publisher sets. It can't natively consume AWS service events or SaaS partner events.
- **C** — Step Functions orchestrates workflows; it isn't an event router or an ingestion point for external sources.
- **D** — SQS is a queue with no routing logic and no event source integration.

**Pattern:** "third-party SaaS" or "AWS service events" plus "route based on content" is EventBridge. SNS is the intended distractor.
</details>

---

**Q9.** A custom application publishes `OrderPlaced` events to a custom event bus named `orders`. An enabled rule on that bus should invoke a Lambda function, but the function never runs. The rule's `MatchedEvents` metric is greater than zero, and `FailedInvocations` is rising. What is the most likely cause?

- **A.** The rule's event pattern does not match the `detail-type` the application sends
- **B.** The Lambda function's resource-based policy does not allow `events.amazonaws.com` to invoke it from that rule
- **C.** The function's reserved concurrency is set too high
- **D.** The events are being sent to the default event bus instead of `orders`

<details><summary>Answer</summary>

**B.** `MatchedEvents` above zero shows that the bus and pattern are working, so the failure is delivery to the target. Rising `FailedInvocations` with no function runs points to missing invoke permission (or a deleted or misconfigured target). Add a DLQ to the target to capture the failed events.

- **A** — A pattern mismatch also leaves `MatchedEvents` at zero.
- **C** — High reserved concurrency does not block invocations; throttling would show as Lambda throttles, not missing permission.
- **D** — If events went to the wrong bus, this rule would match nothing and `MatchedEvents` would stay at zero.

**Pattern:** read the rule metrics in order. Zero matches means the bus or pattern; matches with failed invocations means the target or permissions.

**Objective:** SOA-C03 Skill 1.2.2 — use EventBridge and troubleshoot event bus rules.
</details>

## 11. Before you move on — self-check

- [ ] SQS vs. Kinesis — what happens to data after it's consumed in each?
- [ ] What single word in a question points to Kinesis Data Streams?
- [ ] Standard vs. FIFO — what does FIFO cost you?
- [ ] What causes duplicate processing, and what fixes it?
- [ ] Why put an SQS queue between SNS and each consumer?
- [ ] Three things EventBridge does that SNS cannot
- [ ] Data Streams vs. Firehose — two deciding factors
- [ ] Which metric should drive scaling for queue consumers, and why not CPU?
- [ ] When is Amazon MQ the right answer?
- [ ] Step Functions Standard vs. Express
- [ ] Maximum SQS message size, and what to do when you exceed it
- [ ] Maximum SQS retention period

---

**Next:** Module 7 — Resilience, HA & Disaster Recovery (load balancers, Multi-AZ vs. Multi-Region, the four DR strategies).
