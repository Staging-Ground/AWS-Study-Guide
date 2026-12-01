# Module 12 — Capstone Reference Architectures & Mixed Review

**Covers:** `[BOTH]` integrated architecture selection and review · **Est. time:** 6–8 hrs

This capstone brings together the services and decisions from Modules 1–11. The architecture examples are study cases, not lab instructions. For SOA-C03, focus on operating, monitoring, and troubleshooting the components; architecture-design questions are primarily SAA-C03 scope.

The 48 original questions at the end deliberately mix topics, and each is set in one of the six architectures. Try to identify the exam focus and objective before opening each answer. They are practice questions, not real exam items or an exam dump.

---

## 1. Highly available three-tier web application

### Requirements

- Public web traffic must continue through an instance or Availability Zone failure.
- The application tier is stateless and scales with demand.
- A relational database requires managed failover.
- Operators need actionable metrics, logs, alarms, and a tested recovery process.

```text
Users
  |
Route 53 / optional CloudFront + WAF
  |
Application Load Balancer (public subnets, 2+ AZs)
  |
Auto Scaling group (application instances in private subnets, 2+ AZs)
  |                         \
RDS Multi-AZ                  S3 (uploads/static objects)
  |
AWS Backup / automated backups
```

### Decisions and tradeoffs

- Use an ALB for HTTP/HTTPS host- and path-based routing. A load balancer is not a substitute for application health checks: the target group's path, port, expected response, and security-group relationships must be correct.
- Put application instances in private subnets and expose only the load balancer. Scale horizontally with a target-tracking policy; externalize session state to ElastiCache or a suitable database so any healthy instance can serve a request.
- Use RDS Multi-AZ for managed availability and failover. Use read replicas when read throughput is the constraint; a standard Multi-AZ standby is not a read-scaling target.
- Store uploaded objects in S3 rather than on instance disks. Use a gateway endpoint for private same-Region S3 access from a VPC when appropriate.
- Use CloudWatch metrics/alarms and logs; add the CloudWatch agent for guest memory and disk utilization. Use CloudTrail for API activity and Config for configuration compliance.
- Multi-AZ handles an AZ failure; it is not a regional disaster-recovery strategy. Select backup, pilot light, warm standby, or active/active only after comparing RTO, RPO, cost, and application capability.

**Exam emphasis:** SAA-C03 Domain 2; SOA-C03 Domains 1–2 and operational parts of Domain 5.

---

## 2. Serverless web application

### Requirements

- Serve static assets globally and securely.
- Keep application compute elastic without managing servers.
- Store application data with predictable scaling and protect credentials.

```text
Users
  |
CloudFront + AWS WAF
  |                    \
S3 (private origin)     API Gateway
                         |
                       Lambda
                         |
                    DynamoDB

Secrets Manager / IAM roles / KMS / CloudWatch
```

### Decisions and tradeoffs

- Use CloudFront with Origin Access Control so users fetch S3 content through the distribution rather than directly from a public bucket. WAF filters HTTP requests; Shield addresses DDoS protection.
- API Gateway provides API authentication, throttling, and optional caching. Lambda is a fit for event-driven functions within its execution limits; long-running or steady, dense processing may fit containers better.
- Choose DynamoDB when the access patterns and key-value/document model fit. On-demand capacity is useful for unpredictable/infrequent request patterns; provisioned capacity with auto scaling can be more economical for stable demand.
- Give Lambda a least-privilege execution role. Store and rotate database/API credentials in Secrets Manager rather than in source code or deployment artifacts.
- CloudFront caching reduces repeated origin requests, but use appropriate cache keys and TTLs. Invalidate only when needed; cache invalidation does not update the origin object.

**Exam emphasis:** SAA-C03 Domains 1–3; SOA-C03 operational monitoring and content-delivery troubleshooting.

---

## 3. Decoupled asynchronous processing

### Requirements

- Accept bursts without losing work when workers are temporarily unavailable.
- Scale processing independently of the request tier.
- Keep failures inspectable and make retries safe.

```text
Clients
  |
API Gateway / web tier
  |
SQS queue --------------------> Dead-letter queue
  |
Lambda or ECS workers
  |                 \
DynamoDB/S3          CloudWatch metrics and logs

EventBridge: route operational events to approved automation
```

### Decisions and tradeoffs

- SQS buffers work and separates the producer from the worker fleet. Use a DLQ for messages that repeatedly fail; do not silently discard them.
- Scale consumers on queue backlog (or backlog per worker), not just CPU. A worker waiting on I/O can have low CPU while the queue grows.
- Standard SQS provides at-least-once delivery; make processing idempotent. Set visibility timeout long enough for normal processing and extend it for unusually long tasks.
- Use SNS-to-SQS fanout when multiple independent consumers each need a durable copy. Use Kinesis Data Streams instead when consumers need retained records and replay.
- Use EventBridge for event routing and rule-based automation. Route only approved events to Systems Manager Automation or Lambda, with scoped permissions and an auditable execution history.

**Exam emphasis:** SAA-C03 Domain 2; SOA-C03 Domains 1 and 3.

---

## 4. Hybrid enterprise connectivity

### Requirements

- On-premises systems need private access to application VPCs.
- DNS must resolve selected names in both directions.
- The company wants a resilient primary and backup path.

```text
On-premises network
   |                         \
Direct Connect                Site-to-Site VPN (backup)
   \                           /
        Transit Gateway
        /              \
Application VPC      Shared-services VPC
   |                       |
Private subnets         Route 53 Resolver
                         endpoints/rules
```

### Decisions and tradeoffs

- Transit Gateway provides a hub for many VPC attachments and on-premises connectivity. VPC peering is simpler for a small number of VPCs but is non-transitive.
- Direct Connect provides dedicated connectivity; it is not encrypted by default. If encryption is required, use an IPsec VPN over the connection or another approved encryption design.
- A Site-to-Site VPN can be deployed more quickly and may provide a backup path. Configure routing and failover deliberately; the existence of two links alone does not guarantee traffic will fail over as intended.
- Route 53 Resolver inbound endpoints let on-premises DNS resolvers query VPC DNS. Outbound endpoints and forwarding rules send selected VPC queries to on-premises DNS.
- For SOA-C03, practice verifying routes, BGP/route propagation, security controls, Resolver rules/endpoints, and logs when connectivity fails. Designing hybrid and multi-VPC networking is outside SOA-C03's target-candidate scope.

**Exam emphasis:** SAA-C03 Domains 1 and 3; SOA-C03 Domain 5 operational configuration and troubleshooting only.

---

## 5. Multi-Region customer-facing application

### Requirements

- Serve global users with low latency.
- Recover from a regional failure.
- Keep the data strategy consistent with whether the workload is active/passive or active/active.

```text
Global users
  |
CloudFront / Route 53 health-aware or latency routing
  |                                      |
Region A                                 Region B
ALB + application tier                   ALB + application tier
  |                                      |
Primary database / DynamoDB Global Tables / replicated S3
```

### Decisions and tradeoffs

- CloudFront caches static content near users. Route 53 routing policies can direct traffic based on latency, health, or another stated requirement.
- A multi-Region architecture costs more and introduces replication, consistency, and operational complexity. Do not select it for an AZ-only failure requirement.
- DynamoDB Global Tables support multi-Region, multi-active data access; applications still need to account for replication and conflict behavior.
- Aurora Global Database has a primary Region and secondary Regions; it is not the same as multi-writer active/active relational storage.
- S3 Cross-Region Replication requires versioning on source and destination and is asynchronous. Include object ownership, encryption, delete-marker, and replication-latency requirements in the design.
- Define regional failover procedures and test them. DNS failover does not itself replicate data or validate that the secondary can handle production load.

**Exam emphasis:** SAA-C03 Domains 2–3; selected SOA-C03 Domain 2 recovery operations.

---

## 6. Data lake and analytics pipeline

### Requirements

- Ingest both files and streaming events.
- Preserve raw data, transform it for analysis, and control access.
- Let analysts query without running a database server for every dataset.

```text
Files / databases             Streaming events
      |                              |
DataSync / DMS                  Kinesis Data Streams
      |                              |
      +-----------> S3 raw zone <----+ (or Firehose delivery)
                         |
                    AWS Glue crawler/jobs
                         |
                   S3 curated zone
                    /           \
               Athena        Redshift
                    \           /
                    AWS Quick Sight

Lake Formation + IAM + KMS + CloudTrail + lifecycle policies
```

### Decisions and tradeoffs

- DataSync moves files/objects; DMS migrates database records and can use full load plus CDC. Kinesis Data Streams handles retained/replayable streams; Firehose is a managed delivery path.
- Glue discovers schemas, catalogs data, and runs ETL. Athena queries S3 data without a provisioned query cluster; Redshift fits sustained warehouse workloads.
- Separate raw and curated data, apply lifecycle and retention rules, and restrict access with IAM, Lake Formation, S3 policies, and KMS as required.
- Encrypt sensitive data and log access. Avoid broad bucket access simply to simplify analytics.
- Data landing successfully is not equivalent to valid analytics data: monitor failed transfers/jobs, validate schemas and record counts, and preserve a recoverable raw copy where required.

**Exam emphasis:** SAA-C03 Domain 3, Task 3.5 and Domain 4, Task 4.1; selected SOA-C03 monitoring and data-protection skills.

---

## 7. Mixed scenario review

These 48 questions are interleaved across exams and domains. Each one is set in one of the six reference architectures above, so the context comes from a design you have already studied. None of them repeats a question from the two domain practice banks. Answers give the exam and objective so you can map misses to a domain and module. All items are question-and-answer practice; none require a lab.

### Q1. (Three-tier app) Uneven load across zones

The three-tier application is moved behind a Network Load Balancer for a TCP service. AZ-a has four targets and AZ-b has two. The AZ-b targets run at twice the CPU of the AZ-a targets. What is the most likely cause?

- **A.** The deregistration delay is too long, so the AZ-a targets are still draining
- **B.** Sticky sessions are pinning clients to the AZ-b targets
- **C.** Slow start mode is enabled on the AZ-a target group
- **D.** Cross-zone load balancing is turned off, which is the default for NLBs, so each AZ's node splits traffic only among its own targets

<details><summary>Answer and explanations</summary>

**Correct: D.** With cross-zone load balancing off, each NLB node sends its share (half) to its own AZ's targets: two targets share half the traffic in AZ-b, while four share the other half in AZ-a. Turning it on spreads traffic evenly across all six targets. For NLBs, traffic sent across AZs incurs inter-AZ data transfer charges, so make the choice deliberately.

- **A:** Draining targets receive no new connections; it would not make the other AZ busier.
- **B:** Stickiness affects individual clients, not a consistent 2:1 imbalance between AZs.
- **C:** Slow start is an ALB feature and only affects newly registered targets briefly.

**Objective:** SOA-C03 Skill 2.2.1 — configure and troubleshoot ELB.
</details>

### Q2. (Three-tier app) Broken instances stay in service

The application process on several instances has crashed. The ALB marks those targets unhealthy, but the Auto Scaling group keeps them InService and never replaces them. What should the operator change?

- **A.** Add a step scaling policy on the target group's `UnHealthyHostCount` metric
- **B.** Enable instance scale-in protection on the group
- **C.** Add ELB health checks to the Auto Scaling group
- **D.** Shorten the ALB health check interval and the healthy threshold

<details><summary>Answer and explanations</summary>

**Correct: C.** By default, Auto Scaling uses EC2 status checks, which pass while the operating system runs. Adding ELB health checks makes the group replace instances that the load balancer reports as unhealthy.

- **A:** Scaling out adds capacity but leaves the broken instances running.
- **B:** Scale-in protection stops instances from being terminated, which is the opposite of what is needed.
- **D:** The ALB already detects the failure. The group simply does not listen to it.

**Objective:** SOA-C03 Skill 2.2.1 — configure and troubleshoot ELB health checks.
</details>

### Q3. (Three-tier app) 502 errors after a deploy

After a new application build is deployed, the ALB returns intermittent HTTP 502 errors. ALB access logs show the target closing connections. The new build set its HTTP keep-alive timeout to 30 seconds, and the ALB idle timeout is 60 seconds. What is the fix?

- **A.** Set the app's keep-alive timeout above the ALB idle timeout
- **B.** Enable cross-zone load balancing on the ALB
- **C.** Increase the target group's deregistration delay to 300 seconds
- **D.** Lower the ALB's health check timeout to 2 seconds

<details><summary>Answer and explanations</summary>

**Correct: A.** If the target closes an idle connection that the ALB still considers open, the next request sent on it fails with a 502. The target's keep-alive timeout should exceed the ALB idle timeout.

- **B:** Cross-zone balancing is on by default for ALBs, and it is unrelated to closed connections.
- **C:** Deregistration delay applies to targets being removed, not to healthy targets.
- **D:** Health check timing does not affect connection reuse.

**Objective:** SOA-C03 Skill 5.3.2 — interpret ELB access logs to troubleshoot issues.
</details>

### Q4. (Three-tier app) Ship logs before termination

When the Auto Scaling group scales in, instances are terminated before their last application logs reach S3. The team needs every instance to run a log flush script and confirm it worked before it terminates. What should it configure?

- **A.** A longer target group deregistration delay
- **B.** A termination lifecycle hook that waits for the log upload
- **C.** A shutdown script added to the instances' user data that uploads the logs
- **D.** Scale-in protection on all instances

<details><summary>Answer and explanations</summary>

**Correct: B.** Lifecycle hooks hold the instance in a wait state until the action completes (or the timeout expires), which leaves time for cleanup work.

- **A:** Deregistration delay drains connections at the load balancer; it does not delay instance termination for custom work.
- **C:** User data runs at launch, not at termination, and a shutdown hook gives no confirmed completion.
- **D:** Protected instances are not terminated at all, which breaks scale-in.

**Objective:** SOA-C03 Skill 2.1.1 — configure and manage scaling mechanisms.
</details>

### Q5. (Three-tier app) Storage running out

The RDS database's `FreeStorageSpace` metric declines steadily by about 2% a week. The team wants to avoid a storage-full outage with the least ongoing effort. What should it do?

- **A.** Enable RDS storage autoscaling with a maximum threshold
- **B.** Add a read replica to absorb some of the data
- **C.** Create a CloudWatch alarm and resize storage manually whenever it fires
- **D.** Take a snapshot and restore it to a larger instance class

<details><summary>Answer and explanations</summary>

**Correct: A.** Storage autoscaling grows allocated storage automatically when free space runs low, without downtime, up to the limit you set.

- **B:** A replica holds a full copy of the data; it does not reduce the primary's storage.
- **C:** An alarm is useful, but manual resizing is the ongoing effort the team wants to avoid.
- **D:** Instance class sets compute and memory; storage is a separate setting, and a restore adds downtime.

**Objective:** SOA-C03 Skill 2.1.3 — configure and manage scaling in managed databases.
</details>

### Q6. (Three-tier app) Failover takes too long

During a Multi-AZ failover test, the database is available again in under two minutes, but the application keeps failing for 10 more minutes. Restarting the application fixes it immediately. What is the most likely cause, and the fix?

- **A.** The security group rules did not move to the standby. Duplicate them in the other AZ
- **B.** The standby was promoted in the wrong AZ. Pin the primary to one AZ
- **C.** The application caches DNS beyond the endpoint's TTL. Honor the TTL, or put RDS Proxy in front of the database to shorten failover for clients
- **D.** The failover was incomplete. Add a read replica to take over sooner

<details><summary>Answer and explanations</summary>

**Correct: C.** Failover repoints the endpoint's DNS name to the new primary. Clients that cache the old IP address keep failing until they resolve the name again. RDS Proxy holds connections and reconnects to the new primary on the clients' behalf.

- **A:** Security groups belong to the DB instance, not to an AZ, and apply after failover.
- **B:** Either AZ can host the primary; that is how Multi-AZ works.
- **D:** The database recovered in under two minutes; the problem is on the client side.

**Objective:** SAA-C03 Task 2.2 — design highly available architectures; SOA-C03 Skill 1.3.5 (RDS Proxy).
</details>

### Q7. (Three-tier app) Slow deployments

Rolling deployments take far longer than expected. Each batch of instances sits in `draining` for 5 minutes, even though application requests finish in under 2 seconds. What should the team adjust?

- **A.** Lower the health check interval so the old targets are marked unhealthy sooner
- **B.** Lower the ALB idle timeout
- **C.** Raise the Auto Scaling group's default cooldown
- **D.** Lower the deregistration delay to just above the longest request

<details><summary>Answer and explanations</summary>

**Correct: D.** The default deregistration delay is 300 seconds. Short requests need only a few seconds to drain.

- **A:** Health check timing affects how quickly new targets become healthy, not how long old ones drain.
- **B:** The idle timeout controls idle connections, not how long a target drains.
- **C:** A cooldown slows scaling activities, which would make the deployment slower still.

**Objective:** SOA-C03 Skill 3.1.5 — implement deployment strategies.
</details>

### Q8. (Serverless app) Other functions throttled

In the serverless application, one Lambda function was given reserved concurrency of 900 in an account whose concurrency quota is 1,000. Since then, other functions are frequently throttled during traffic peaks. What is the cause?

- **A.** API Gateway throttling applies the reserved value to every route
- **B.** Reserved concurrency sets that capacity aside for the one function, leaving only 100 for every other function to share
- **C.** Reserved concurrency caps the account at 900 concurrent executions in total
- **D.** The other functions need provisioned concurrency before they can scale

<details><summary>Answer and explanations</summary>

**Correct: B.** Reserved concurrency both guarantees and caps a function's concurrency, and it is subtracted from the pool all other functions share. Lower the reservation or request a quota increase.

- **A:** Lambda reserved concurrency and API Gateway throttling are separate settings.
- **C:** The account quota is still 1,000; the reservation just partitions it.
- **D:** Provisioned concurrency keeps environments warm; it does not create concurrency beyond the quota.

**Objective:** SOA-C03 Skill 2.1.1 — configure and manage scaling mechanisms (Lambda concurrency).
</details>

### Q9. (Serverless app) Cold-start latency

A Java Lambda function behind API Gateway has p99 latency spikes caused by cold starts during the morning traffic ramp. Latency must be consistent, and the ramp is predictable. What should the architect use?

- **A.** Reserved concurrency set to the expected peak
- **B.** More memory for the function, without any concurrency change
- **C.** An EventBridge rule that invokes the function every 5 minutes to keep it warm
- **D.** Provisioned concurrency on a function alias, scaled on a schedule with Application Auto Scaling

<details><summary>Answer and explanations</summary>

**Correct: D.** Provisioned concurrency keeps initialized execution environments ready, and scheduled scaling matches it to the predictable ramp. (Lambda SnapStart is another option for Java.)

- **A:** Reserved concurrency guarantees capacity but does not pre-initialize any environments.
- **B:** More memory shortens initialization somewhat but does not eliminate cold starts.
- **C:** A ping keeps very few environments warm and cannot cover the concurrency of a traffic ramp.

**Objective:** SAA-C03 Task 3.2 — design high-performing and elastic compute solutions.
</details>

### Q10. (Serverless app) Lambda in a VPC cannot reach DynamoDB

A Lambda function was attached to private subnets to reach an RDS database. Since then, its DynamoDB calls time out. The subnets have no NAT gateway. What is the most cost-effective fix?

- **A.** Add a NAT gateway to each AZ and route the private subnets through it
- **B.** Detach the function from the VPC and expose the database publicly
- **C.** Add a DynamoDB gateway endpoint to the subnets' route tables
- **D.** Assign public IP addresses to the function's network interfaces

<details><summary>Answer and explanations</summary>

**Correct: C.** A VPC-attached function only has the network paths its subnets have. A gateway endpoint gives private access to DynamoDB at no charge.

- **A:** NAT works but adds hourly and per-GB charges for traffic that a free endpoint handles.
- **B:** Exposing the database publicly trades one problem for a security risk.
- **D:** Lambda network interfaces never get public IP addresses.

**Objective:** SAA-C03 Task 4.4 — design cost-optimized network architectures.
</details>

### Q11. (Serverless app) 403 errors after enabling OAC

The team switches the S3 origin to Origin Access Control and removes public access from the bucket. CloudFront now returns 403 for every object. The objects are encrypted with SSE-KMS using a customer managed key. Which TWO changes are needed? (Select TWO)

- **A.** Re-enabling S3 Block Public Access exceptions for the bucket
- **B.** Adding the distribution's IP ranges to the bucket policy
- **C.** A bucket policy allowing the `cloudfront.amazonaws.com` service principal `s3:GetObject`, conditioned on the distribution's ARN
- **D.** A key policy statement allowing the same service principal `kms:Decrypt` for that distribution
- **E.** Converting the bucket to a static website endpoint origin

<details><summary>Answer and explanations</summary>

**Correct: C and D.** OAC signs requests as the CloudFront service principal, which needs S3 permission and, for SSE-KMS objects, permission to use the key.

- **A:** The goal is a private bucket. OAC requests are authenticated, not public.
- **B:** IP ranges are not how OAC is authorized, and the ranges change.
- **E:** Website endpoints do not support OAC and must be public.

**Objective:** SAA-C03 Task 1.2 — design secure workloads (CloudFront with a private S3 origin).
</details>

### Q12. (Serverless app) Protect a premium video library

Paying subscribers stream a premium video library that consists of thousands of segment files served through CloudFront. Access must be limited to subscribers without changing every URL in the player. What should the architect use?

- **A.** CloudFront signed URLs for each segment file
- **B.** CloudFront signed cookies
- **C.** AWS WAF geographic match rules
- **D.** S3 presigned URLs generated by Lambda

<details><summary>Answer and explanations</summary>

**Correct: B.** Signed cookies authorize access to many files (for example, a whole path) without changing their URLs.

- **A:** Signed URLs work per object, so thousands of URLs would need rewriting.
- **C:** Geographic matching restricts by country, not by subscription.
- **D:** Presigned URLs bypass CloudFront and its caching, and they also work per object.

**Objective:** SAA-C03 Task 1.2 — design secure application access.
</details>

### Q13. (Serverless app) Throttling on a hot key

A DynamoDB table uses `status` as its partition key, with values `open` and `closed`, and nearly all writes are `open` items. Writes are throttled even though the table's total consumed capacity is low. What is the best design fix?

- **A.** Choose a high-cardinality partition key (for example, the order ID) and query by status through a GSI if needed
- **B.** Add a DAX cluster in front of the table
- **C.** Enable DynamoDB Streams on the table
- **D.** Switch the table to on-demand capacity mode so it absorbs the write spikes

<details><summary>Answer and explanations</summary>

**Correct: A.** With only two key values, writes concentrate on a single partition, which has a per-partition throughput limit. A high-cardinality key spreads the load across partitions.

- **B:** DAX caches reads; it does not help a write hot spot.
- **C:** Streams capture changes; they do not change how writes are distributed.
- **D:** On-demand removes table-level capacity planning but does not lift the per-partition limit.

**Objective:** SAA-C03 Task 3.3 — determine high-performing database solutions.
</details>

### Q14. (Serverless app) Expire session records

Session items in DynamoDB must be deleted 24 hours after creation, without consuming write capacity for the deletes and without running a cleanup job. What should the team do?

- **A.** Schedule a Lambda function every hour to scan and delete expired items
- **B.** Create a new table every day and delete the previous day's table
- **C.** Use a DynamoDB Streams trigger to delete each item 24 hours later
- **D.** Enable DynamoDB Time to Live on an expiry attribute

<details><summary>Answer and explanations</summary>

**Correct: D.** TTL deletes expired items in the background at no cost in write capacity. (Deletion usually happens within a few days of expiry, so filter expired items in queries if precision matters.)

- **A:** Scans and deletes consume capacity, and the function is code to maintain.
- **B:** This works for some time-series designs but complicates every query and every access path.
- **C:** Streams fire on changes; they cannot schedule a future delete.

**Objective:** SAA-C03 Task 4.3 — design cost-optimized database solutions.
</details>

### Q15. (Serverless app) Repeated GET requests

A public `GET /catalog` API returns data that changes once an hour, and the same requests hit Lambda thousands of times a minute. The team wants to reduce Lambda invocations and latency with the least effort. What should it enable?

- **A.** API Gateway caching for that method
- **B.** A DAX cluster for the function's DynamoDB reads
- **C.** Reserved concurrency set to a lower limit
- **D.** Provisioned concurrency on the function

<details><summary>Answer and explanations</summary>

**Correct: A.** API Gateway caching returns cached responses without invoking the backend. (CloudFront in front of the API is a similar option.)

- **B:** DAX speeds up the database read but still invokes Lambda every time.
- **C:** Lowering the limit causes throttling instead of reducing work.
- **D:** Warm environments still run for every request.

**Objective:** SAA-C03 Task 3.4 — determine high-performing network architectures (API caching).
</details>

### Q16. (Serverless app) Observing an AI feature

The serverless application adds a summarization feature that calls a foundation model on Amazon Bedrock. Operations needs CloudWatch metrics for invocation latency and throttling, plus a log of prompts and responses for audit. What should the team configure?

- **A.** Enable VPC Flow Logs on the function's subnets to capture the request bodies
- **B.** Bedrock's CloudWatch metrics plus model invocation logging
- **C.** Add X-Ray tracing to the function, which records the model's responses
- **D.** Enable CloudTrail data events, which record prompt and response text

<details><summary>Answer and explanations</summary>

**Correct: B.** Bedrock publishes runtime metrics to CloudWatch, and model invocation logging records request and response data to the destination you choose.

- **A:** Flow logs carry IP flow metadata only and never packet contents.
- **C:** X-Ray traces timing across services, not payloads.
- **D:** CloudTrail records API activity metadata, not the full prompt and response content.

**Objective:** SOA-C03 Skill 1.1.1 — configure monitoring and logging for workloads, including AI workloads.
</details>

### Q17. (Decoupled processing) Reprocess failed messages

Messages that repeatedly failed processing went to the dead-letter queue. The bug is now fixed, and the team wants those messages processed again with the least effort. What should it do?

- **A.** Point the workers at the DLQ permanently
- **B.** Raise `maxReceiveCount` on the redrive policy so the messages return automatically
- **C.** Start a DLQ redrive to move the messages back to the source queue
- **D.** Delete the DLQ and recreate it so the messages return to the source queue

<details><summary>Answer and explanations</summary>

**Correct: C.** SQS redrive moves messages from a DLQ back to their source queue (or another queue) from the console or API.

- **A:** This mixes failure handling with normal processing and leaves the DLQ unusable for future failures.
- **B:** The setting affects future messages; messages already in the DLQ stay there.
- **D:** Deleting the queue deletes the messages.

**Objective:** SOA-C03 Skill 1.2.1 — identify and remediate issues.
</details>

### Q18. (Decoupled processing) Ordering per customer

Events for each customer must be processed in order, but events for different customers can be processed in parallel to keep throughput high. The design uses an SQS FIFO queue. What should the producer set?

- **A.** A unique deduplication ID per customer
- **B.** A delivery delay of 0 seconds on every message
- **C.** The same message group ID on every message
- **D.** A message group ID equal to the customer ID

<details><summary>Answer and explanations</summary>

**Correct: D.** FIFO preserves order within a message group, and different groups are processed in parallel.

- **A:** Deduplication IDs prevent duplicate sends; they do not control ordering or parallelism.
- **B:** The delivery delay has nothing to do with ordering.
- **C:** One group serializes every message, which destroys throughput.

**Objective:** SAA-C03 Task 2.1 — design scalable and loosely coupled architectures.
</details>

### Q19. (Decoupled processing) One bad message reprocesses the batch

A Lambda function consumes an SQS queue in batches of 10. When one message fails, the entire batch returns to the queue and successful messages are processed again. What should the team configure?

- **A.** Enable `ReportBatchItemFailures` and return the failed IDs
- **B.** Raise the function's reserved concurrency so batches finish before the visibility timeout
- **C.** Increase the queue's visibility timeout
- **D.** Set the batch size to 1

<details><summary>Answer and explanations</summary>

**Correct: A.** Partial batch responses tell Lambda which messages failed, so only those return to the queue.

- **B:** More concurrency does not change how batch failures are handled.
- **C:** A longer timeout delays the retry; the whole batch is still retried.
- **D:** This works, but it cuts throughput and raises cost.

**Objective:** SAA-C03 Task 2.1 — design loosely coupled architectures.
</details>

### Q20. (Decoupled processing) Workflow with human approval

An order workflow calls three services in sequence with retries, then waits up to 3 days for a manager's approval before fulfillment. Which orchestration fits?

- **A.** A Step Functions Express workflow
- **B.** A Step Functions Standard workflow with a task token for approval
- **C.** Lambda functions that call each other in a chain
- **D.** An SQS delay queue that holds each order for 3 days before a worker resumes it

<details><summary>Answer and explanations</summary>

**Correct: B.** Standard workflows run for up to a year with exactly-once step execution, and task tokens pause until an external callback arrives.

- **A:** Express workflows are limited to 5 minutes.
- **C:** Chained functions duplicate retry logic, and a function cannot wait 3 days (the maximum is 15 minutes).
- **D:** SQS delays cap at 15 minutes and provide no orchestration.

**Objective:** SAA-C03 Task 2.1 — design loosely coupled architectures (orchestration).
</details>

### Q21. (Decoupled processing) Only some events to one consumer

An SNS topic fans out order events to several SQS queues. The fraud team's queue should receive only orders over $1,000, without changing the publisher or the other subscribers. What should the team do?

- **A.** Have the fraud consumer discard orders under $1,000 after receiving them
- **B.** Create a second topic for high-value orders and have the publisher choose a topic
- **C.** A subscription filter policy on the fraud queue's subscription
- **D.** Add an SQS queue policy that rejects messages under $1,000

<details><summary>Answer and explanations</summary>

**Correct: C.** Filter policies apply per subscription, so only matching messages are delivered to that queue. (The amount must be in a message attribute or, with payload-based filtering, in the message body.)

- **A:** This works but pays to deliver and process messages the consumer does not want.
- **B:** This changes the publisher, which the requirement rules out.
- **D:** Queue policies control who may send to the queue, not what the message contains.

**Objective:** SAA-C03 Task 2.1 — design loosely coupled architectures (fanout filtering).
</details>

### Q22. (Decoupled processing) Stream consumer falling behind

A Kinesis Data Streams consumer's `GetRecords.IteratorAgeMilliseconds` keeps rising during peaks, while the stream's incoming data stays within shard limits. The consumer is a Lambda function. What should the team try first?

- **A.** Switch the producer to the KPL with aggregation enabled
- **B.** Increase the event source mapping's parallelization factor, or add shards so more consumers run in parallel
- **C.** Increase the stream's retention period
- **D.** Lower the Lambda function's memory to reduce cost per batch

<details><summary>Answer and explanations</summary>

**Correct: B.** Rising iterator age means records are read more slowly than they arrive. More parallel processing per shard, or more shards, increases consumer throughput.

- **A:** Aggregation helps producers stay within ingest limits; ingest is not the problem here.
- **C:** Longer retention keeps records available longer but does not process them any faster.
- **D:** Less memory means less CPU, which slows processing further.

**Objective:** SOA-C03 Skill 1.2.1 — analyze performance metrics and remediate issues.
</details>

### Q23. (Hybrid connectivity) Maximum Direct Connect resiliency

The hybrid design's critical production traffic requires the highest resiliency AWS recommends for Direct Connect. Which design meets this?

- **A.** Separate connections terminating on separate devices in at least two Direct Connect locations
- **B.** A link aggregation group (LAG) of four connections at one location
- **C.** Two connections at one Direct Connect location
- **D.** One connection with a Site-to-Site VPN backup

<details><summary>Answer and explanations</summary>

**Correct: A.** AWS's maximum resiliency model uses redundant connections at more than one location, so a device failure or a whole-location failure can be survived.

- **B:** A LAG at one location shares that location as a single point of failure.
- **C:** This protects against a device or connection failure, but not against losing the location.
- **D:** This is a valid lower-cost design, but VPN backup over the internet is not maximum resiliency.

**Objective:** SAA-C03 Task 2.2 — design highly available hybrid connectivity.
</details>

### Q24. (Hybrid connectivity) Encrypt Direct Connect at line rate

Security requires encrypting the 100 Gbps dedicated Direct Connect connection at line rate, without IPsec tunnel throughput limits. What should the architect use?

- **A.** KMS encryption on the virtual interface
- **B.** A security group that requires TLS
- **C.** A Site-to-Site VPN over a transit virtual interface
- **D.** MACsec on the dedicated connection

<details><summary>Answer and explanations</summary>

**Correct: D.** MACsec provides Layer 2 encryption on supported dedicated connections at full link speed.

- **A:** KMS manages keys for data at rest. It does not encrypt network links.
- **B:** Security groups filter traffic; they do not require or provide encryption.
- **C:** IPsec over Direct Connect is valid, but each VPN tunnel is limited to a fraction of 100 Gbps.

**Objective:** SAA-C03 Task 1.2 — secure external network connections.
</details>

### Q25. (Hybrid connectivity) On-premises clients resolve private names

On-premises clients must resolve records in a Route 53 private hosted zone associated with the shared-services VPC. What should be configured?

- **A.** Making the private hosted zone public so the internet can resolve it
- **B.** A Route 53 Resolver outbound endpoint with a forwarding rule for the domain
- **C.** A Route 53 Resolver inbound endpoint in the VPC, with on-premises DNS servers forwarding the zone's domain to its IP addresses
- **D.** Adding the VPC's `.2` resolver address directly to the on-premises clients

<details><summary>Answer and explanations</summary>

**Correct: C.** Inbound endpoints accept DNS queries from outside the VPC and answer them using the VPC's view, including private hosted zones.

- **A:** This exposes internal names and defeats the point of a private zone.
- **B:** Outbound endpoints send queries from the VPC to on-premises DNS, which is the opposite direction.
- **D:** The VPC's built-in resolver only answers queries from inside the VPC.

**Objective:** SOA-C03 Skill 5.2.1 — configure DNS (Route 53 Resolver).
</details>

### Q26. (Hybrid connectivity) Keep dev away from prod

Development and production VPCs both attach to the transit gateway. Both must reach shared services, but development must never reach production. What should the network team configure?

- **A.** Separate TGW route tables per environment, without routes between dev and prod
- **B.** Security groups in the shared-services VPC that deny development traffic
- **C.** One shared transit gateway route table, with NACLs in the production subnets denying development CIDRs
- **D.** A separate transit gateway for each environment, peered together

<details><summary>Answer and explanations</summary>

**Correct: A.** Transit gateway route tables segment traffic: the development table contains routes to shared services but none to production.

- **B:** Security groups have no deny rules, and filtering in shared services does not stop development reaching production.
- **C:** This can work, but it relies on every NACL being right rather than on routing that never offers the path.
- **D:** This adds cost and complexity, and peering would reconnect the environments anyway.

**Objective:** SAA-C03 Task 1.2 — design secure network segmentation.
</details>

### Q27. (Hybrid connectivity) Remote employees

200 remote employees need secure access from their laptops to applications in the application VPC, authenticated against the corporate directory, without the company running VPN servers. What should it use?

- **A.** AWS Site-to-Site VPN from each laptop
- **B.** A bastion host in a public subnet
- **C.** AWS Client VPN with directory or SAML authentication
- **D.** Direct Connect hosted connections for each employee's home network

<details><summary>Answer and explanations</summary>

**Correct: C.** Client VPN is a managed OpenVPN-based service for individual users, with directory or SAML authentication.

- **A:** Site-to-Site VPN connects networks, not individual laptops.
- **B:** A bastion gives shell access, not application network access, and adds a host to secure and patch.
- **D:** Direct Connect is for data centers, not individual laptops.

**Objective:** SAA-C03 Task 1.2 — design secure access to workloads.
</details>

### Q28. (Hybrid connectivity) Prevent the next overlap

After a painful re-addressing project, the company wants new VPCs in every account to get non-overlapping CIDRs automatically from a central plan, with visibility into what has been allocated. What should it use?

- **A.** An SCP that denies `ec2:CreateVpc` unless the CIDR is within 10.0.0.0/8
- **B.** A spreadsheet of allocations maintained by the network team
- **C.** AWS Config rules that flag overlapping VPCs after creation
- **D.** VPC IPAM pools shared across the organization

<details><summary>Answer and explanations</summary>

**Correct: D.** IPAM allocates CIDRs from hierarchical pools, prevents overlap, and tracks usage across accounts and Regions.

- **A:** Staying inside 10.0.0.0/8 still allows VPCs to overlap each other.
- **B:** Manual tracking is how the overlap happened in the first place.
- **C:** Detection after creation does not prevent the overlap.

**Objective:** SAA-C03 Task 1.2 — design secure, scalable network architectures; SOA in-scope service (IPAM).
</details>

### Q29. (Hybrid connectivity) Inspection drops return traffic

All traffic between VPCs passes through firewall appliances in an inspection VPC attached to the transit gateway, with appliances in two AZs. Some flows fail because responses return through a different AZ's appliance, which has no record of the session. What fixes this?

- **A.** Add a security group rule allowing return traffic on the appliances
- **B.** Enable appliance mode on the inspection VPC attachment
- **C.** Use a separate transit gateway for each AZ
- **D.** Turn on cross-zone load balancing for the transit gateway

<details><summary>Answer and explanations</summary>

**Correct: B.** Appliance mode keeps both directions of a flow on the same AZ's network interface for its whole life, so stateful appliances see symmetric traffic.

- **A:** The problem is asymmetric routing, not a filtering rule.
- **C:** Splitting transit gateways by AZ adds complexity without solving flow symmetry.
- **D:** Transit gateways have no cross-zone load balancing setting.

**Objective:** SOA-C03 Skill 5.3.1 — troubleshoot VPC configurations, including transit gateways.
</details>

### Q30. (Multi-Region app) Move away from an impaired AZ

In `us-east-1`, one AZ is having intermittent problems that health checks do not consistently catch. The operator wants to move the ALB's traffic away from that AZ quickly and temporarily, then move it back. What should the operator use?

- **A.** A zonal shift with Amazon Application Recovery Controller (ARC)
- **B.** Change the Route 53 record to point to the other Region
- **C.** Delete the ALB's subnet in that AZ
- **D.** Deregister every target in that AZ from the target group by hand

<details><summary>Answer and explanations</summary>

**Correct: A.** A zonal shift tells the load balancer to stop routing to one AZ for a set time and expires automatically. Zonal autoshift lets AWS start one for you during a detected event.

- **B:** Leaving the Region is excessive when only one AZ is affected.
- **C:** Removing a subnet is a disruptive configuration change, not a reversible traffic shift.
- **D:** This works, but it is slow and error-prone, and it fights Auto Scaling.

**Objective:** SOA-C03 Skill 2.2.2 — configure fault-tolerant systems; SOA in-scope service (ARC).
</details>

### Q31. (Multi-Region app) Controlled Regional failover

For Regional failover, the team wants an operator-controlled switch that works even when parts of the AWS control plane in the failing Region are impaired, with safety rules that prevent both Regions from being turned off at once. What should it use?

- **A.** A Lambda function that updates Route 53 records during an incident
- **B.** A CloudFormation stack update that changes DNS records
- **C.** ARC routing controls with safety rules
- **D.** Route 53 failover records whose health checks probe the application

<details><summary>Answer and explanations</summary>

**Correct: C.** Routing controls are highly available on/off switches that work through Route 53's data plane, and safety rules block unsafe combinations.

- **A:** Updating records depends on the Route 53 control plane and on code that runs during the incident.
- **B:** Stack updates depend on control planes and are slow during an incident.
- **D:** This is automatic failover; it does not give operators reliable manual control.

**Objective:** SAA-C03 Task 2.2 — design highly available, fault-tolerant architectures.
</details>

### Q32. (Multi-Region app) Conflicting global table writes

Users in two Regions occasionally update the same DynamoDB global table item at nearly the same time. How does DynamoDB resolve the conflict, and what does that imply for the application?

- **A.** DynamoDB merges the two items attribute by attribute
- **B.** Last writer wins, based on timestamps, so the application should avoid concurrent updates to the same item across Regions where that matters
- **C.** DynamoDB rejects the second write with a conditional check failure in both Regions
- **D.** DynamoDB holds both versions until the application chooses one

<details><summary>Answer and explanations</summary>

**Correct: B.** Global tables with multi-Region eventual consistency resolve conflicts with last writer wins. Designs often route writes for a given item to one Region. (A strong-consistency mode with different constraints also exists.)

- **A:** No attribute-level merge takes place.
- **C:** Condition checks are evaluated in the Region that receives the write, not across Regions.
- **D:** DynamoDB never keeps both versions for the application to resolve.

**Objective:** SAA-C03 Task 2.2 — design multi-Region data architectures.
</details>

### Q33. (Multi-Region app) Replication within 15 minutes

A compliance rule requires 99.99% of new objects to be replicated to the DR Region within 15 minutes, with metrics and alerts when replication falls behind. What should be enabled?

- **A.** S3 Transfer Acceleration enabled on the destination bucket
- **B.** S3 Batch Replication on a 15-minute schedule
- **C.** Same-Region Replication followed by a daily copy
- **D.** S3 Replication Time Control on the replication rule

<details><summary>Answer and explanations</summary>

**Correct: D.** Replication Time Control is backed by an SLA to replicate 99.99% of objects within 15 minutes, and it adds replication metrics and event notifications.

- **A:** Transfer Acceleration speeds up client uploads, not replication.
- **B:** Batch Replication handles existing objects or retries on demand; it is not a continuous SLA.
- **C:** This misses the 15-minute window entirely.

**Objective:** SAA-C03 Task 2.2 — design resilient storage architectures.
</details>

### Q34. (Multi-Region app) Decrypt in either Region

The application encrypts records on the client side in `us-east-1`, then replicates them to `eu-west-1`, where they must be decrypted without calling across Regions. What should the team use?

- **A.** A key grant to the `eu-west-1` role on the `us-east-1` key
- **B.** Automatic rotation on the `us-east-1` key
- **C.** A KMS multi-Region key, with a replica key in `eu-west-1`
- **D.** Separate single-Region KMS keys in each Region

<details><summary>Answer and explanations</summary>

**Correct: C.** Multi-Region keys share key material and key ID across Regions, so data encrypted in one Region can be decrypted locally in another.

- **A:** A grant permits use of the key, but every decrypt would still call `us-east-1`.
- **B:** Rotation does not make a key available in other Regions.
- **D:** Ciphertext from one key cannot be decrypted with a different key.

**Objective:** SAA-C03 Task 1.3 — determine data security controls.
</details>

### Q35. (Multi-Region app) Planned Region swap

The team wants to move the Aurora Global Database's writer to the secondary Region for a planned Regional maintenance event, with no data loss. Which operation should it use?

- **A.** Detach and promote the secondary cluster
- **B.** A global database switchover
- **C.** Restore the latest snapshot in the secondary Region
- **D.** Create a cross-Region read replica and promote it

<details><summary>Answer and explanations</summary>

**Correct: B.** A switchover synchronizes the secondary before changing roles, so no data is lost and the global topology stays intact.

- **A:** Detach-and-promote is the unplanned disaster path. It can lose data within the replication lag and breaks the global database.
- **C:** Restoring from a snapshot loses every change made since the snapshot and takes much longer.
- **D:** This duplicates what the global database already provides, with a slower and lossier process.

**Objective:** SOA-C03 Skill 2.3.4 — follow disaster recovery procedures.
</details>

### Q36. (Multi-Region app) Prove the backups work

Auditors ask for evidence that the application's AWS Backup recovery points can actually be restored within the RTO. The team wants restores tested on a schedule, with the results and restore times recorded and the test resources cleaned up automatically. What should it use?

- **A.** AWS Backup restore testing with a restore testing plan and validation
- **B.** An AWS Backup Audit Manager framework that checks backup frequency and retention
- **C.** AWS Backup Vault Lock in compliance mode
- **D.** A CloudWatch alarm on the `NumberOfBackupJobsCompleted` metric

<details><summary>Answer</summary>

**A.** Restore testing runs scheduled restores of selected recovery points, records how long they took and whether they succeeded (with optional validation), then deletes the restored resources.

- **B:** Audit Manager checks backup policy compliance, such as frequency and retention, not whether restores work.
- **C:** Vault Lock makes recovery points immutable; it does not prove they restore.
- **D:** Successful backup jobs say nothing about whether the data can be restored or how long that takes.

**Objective:** SOA-C03 Skills 2.3.1 and 2.3.4 — automate backups and follow DR best practices.
</details>

### Q37. (Data lake) Athena scans too much

In the data lake, Athena queries filter by date but scan the entire 40 TB CSV dataset each time, which makes them slow and expensive. Which TWO changes reduce scanned data the most? (Select TWO)

- **A.** Partition the data by date in S3 and register the partitions in the Glue Data Catalog
- **B.** Move the data to S3 Standard-IA
- **C.** Convert the data to a compressed columnar format such as Parquet
- **D.** Enable S3 Transfer Acceleration on the bucket
- **E.** Increase the Athena workgroup's query timeout

<details><summary>Answer and explanations</summary>

**Correct: A and C.** Partition pruning skips dates the query does not need, and columnar files let Athena read only the columns referenced, compressed. Athena charges per byte scanned.

- **B:** A colder storage class changes storage cost, not bytes scanned, and adds per-GB retrieval charges.
- **D:** Transfer Acceleration affects uploads, not queries.
- **E:** A longer timeout allows a slow query to finish without making it scan less.

**Objective:** SAA-C03 Task 4.1 — design cost-optimized storage and analytics solutions.
</details>

### Q38. (Data lake) Hide sensitive columns

Analysts must query a customer table in the data lake without seeing the `ssn` and `dob` columns, while the data science team sees every column. What should the architect use?

- **A.** Separate copies of the table with the columns removed, maintained by a Glue job
- **B.** IAM policies that deny `s3:GetObject` for the analysts
- **C.** S3 bucket policies on the objects that contain those columns
- **D.** Lake Formation column-level permissions on the catalog table

<details><summary>Answer and explanations</summary>

**Correct: D.** Lake Formation grants permissions at database, table, column and row level, and integrated engines such as Athena enforce them.

- **A:** This works, but it duplicates data and adds pipelines to maintain and keep in sync.
- **B:** Denying object access blocks the whole table, not just two columns.
- **C:** Columns are not separate objects, so object-level policies cannot hide individual columns.

**Objective:** SAA-C03 Task 1.3 — determine data security controls.
</details>

### Q39. (Data lake) Process only new files

A nightly Glue ETL job reprocesses every file in the raw zone, so runtime and cost grow each day. The job should process only files added since its last successful run. What should the team enable?

- **A.** S3 Lifecycle rules that move processed files to Glacier
- **B.** A larger number of Glue workers
- **C.** Glue job bookmarks
- **D.** A Glue crawler that runs before the job

<details><summary>Answer and explanations</summary>

**Correct: C.** Job bookmarks track what a job has already processed, so later runs pick up only new data.

- **A:** This works around the problem, and archived raw data becomes harder to reprocess when needed.
- **B:** More workers finish the same oversized work faster, at a higher cost.
- **D:** Crawlers update schemas and partitions; they do not track which files a job has processed.

**Objective:** SAA-C03 Task 3.5 — determine data transformation solutions.
</details>

### Q40. (Data lake) Consistent BI performance

Hundreds of analysts run complex joins and aggregations against the curated data all day, and query times vary widely on Athena. The business wants consistent, fast performance for this sustained workload. What should the architect add?

- **A.** An RDS for PostgreSQL instance holding the curated data
- **B.** Amazon EMR clusters launched for each query
- **C.** More Athena workgroups
- **D.** Amazon Redshift, provisioned or Serverless

<details><summary>Answer and explanations</summary>

**Correct: D.** Redshift is a data warehouse built for sustained, concurrent, complex analytics, with consistent performance and features such as materialized views.

- **A:** An OLTP database is not designed for warehouse-scale analytical joins.
- **B:** Per-query clusters have long start-up times and need constant management.
- **C:** Workgroups organize usage and set limits; they do not add capacity or consistency.

**Objective:** SAA-C03 Task 3.3 — determine high-performing database and analytics solutions.
</details>

### Q41. (Data lake) Dashboards for business users

Business users need interactive dashboards over the curated data, with fast responses for many concurrent viewers and no servers to manage. Which service fits?

- **A.** Amazon Managed Grafana
- **B.** Amazon Quick (Quick Sight) with SPICE
- **C.** Athena query results exported to spreadsheets
- **D.** CloudWatch dashboards

<details><summary>Answer and explanations</summary>

**Correct: B.** Quick Sight is the BI service, and SPICE is its in-memory engine for fast, concurrent dashboards.

- **A:** Managed Grafana is aimed at operational metrics and observability data.
- **C:** Spreadsheets are neither interactive dashboards nor centrally managed.
- **D:** CloudWatch dashboards show operational metrics and logs, not business analytics.

**Objective:** SAA-C03 Task 3.5 — select data visualization services.
</details>

### Q42. (Data lake) Ops wants Grafana

The operations team already builds dashboards in Grafana. It wants a managed Grafana that queries CloudWatch and Amazon Managed Service for Prometheus, with sign-in through IAM Identity Center. What should it use?

- **A.** Amazon Managed Grafana
- **B.** CloudWatch cross-account observability
- **C.** Amazon Quick (Quick Sight)
- **D.** Grafana self-hosted on an EC2 Auto Scaling group

<details><summary>Answer and explanations</summary>

**Correct: A.** Managed Grafana runs Grafana workspaces for you, with AWS data source integrations and Identity Center authentication.

- **B:** Cross-account observability shares CloudWatch data across accounts; it does not provide Grafana.
- **C:** Quick Sight is business intelligence, not Grafana.
- **D:** This works, but the team would patch, scale and secure Grafana itself.

**Objective:** SOA-C03 Skill 1.1.1 — configure monitoring for workloads; SOA in-scope service (Managed Grafana).
</details>

### Q43. (Data lake) Find personal data in the raw zone

The raw zone receives files from many sources. The security team must discover which objects contain personal data such as names and card numbers, and get findings in Security Hub. What should it enable?

- **A.** Amazon Inspector
- **B.** AWS Config rules for S3 bucket encryption
- **C.** Amazon Macie sensitive data discovery
- **D.** Amazon GuardDuty S3 Protection

<details><summary>Answer and explanations</summary>

**Correct: C.** Macie inspects S3 object contents for sensitive data and sends findings to Security Hub.

- **A:** Inspector scans workloads for software vulnerabilities.
- **B:** Config checks bucket settings, not what the objects contain.
- **D:** GuardDuty detects suspicious access activity against S3, not sensitive content.

**Objective:** SAA-C03 Task 1.3 — determine data security controls; SOA-C03 Skill 4.2.1 (data classification).
</details>

### Q44. (Data lake) Raw data nobody can alter

Regulations require raw-zone objects to be retained unaltered for 5 years, and no one, including the root user, may delete or overwrite them during that time. What should be configured?

- **A.** S3 Versioning with MFA Delete
- **B.** S3 Object Lock in compliance mode, 5-year retention
- **C.** A bucket policy that denies `s3:DeleteObject` to everyone
- **D.** S3 Object Lock in governance mode

<details><summary>Answer and explanations</summary>

**Correct: B.** Compliance mode prevents any user, including root, from deleting or shortening retention on locked versions until the retention period ends.

- **A:** MFA Delete adds friction for deletes, but an authorized root user can still delete.
- **C:** A bucket policy can be changed by an administrator.
- **D:** Users with a specific permission can bypass governance mode.

**Objective:** SAA-C03 Task 1.3 — determine data security controls (WORM retention).
</details>

### Q45. (Data lake) Failed records in a Firehose stream

A Firehose stream transforms records with a Lambda function before writing them to S3. Some records fail transformation, and the team must keep them for inspection without stopping delivery of good records. What happens, and where should the team look?

- **A.** Failed records go to a dead-letter queue that must be created in SQS
- **B.** Firehose stops delivery until the failed records are fixed
- **C.** Firehose drops failed records silently
- **D.** They go to an error prefix in the destination bucket

<details><summary>Answer and explanations</summary>

**Correct: D.** For S3 destinations, records that fail transformation are delivered to an error prefix (`processing-failed` by default) along with error metadata, and good records continue to flow.

- **A:** Firehose has no SQS DLQ integration for transformation failures.
- **B:** Delivery of good records continues.
- **C:** Failed records are kept, not discarded.

**Objective:** SOA-C03 Skill 1.2.1 — identify and remediate issues in data pipelines.
</details>

### Q46. (Decoupled processing) Email reputation alerts

The application sends order confirmations through Amazon SES. The operations team must be alerted when bounce or complaint rates rise, before the account's sending is paused. What should it configure?

- **A.** CloudWatch alarms on the SES reputation metrics (bounce and complaint rates), with notifications through SNS
- **B.** VPC Flow Logs on the application subnets
- **C.** A Lambda function that polls the recipient mail servers for bounce messages every hour
- **D.** CloudTrail data events for SES

<details><summary>Answer and explanations</summary>

**Correct: A.** SES publishes reputation metrics to CloudWatch, so alarms can warn well before AWS reviews or pauses sending. Configuration-set event destinations can add per-message bounce and complaint detail.

- **B:** Flow logs show network flows, not email delivery results.
- **C:** You cannot poll recipient servers for bounces; bounce and complaint feedback comes from SES.
- **D:** CloudTrail records SES API calls, not delivery outcomes.

**Objective:** SOA-C03 Skill 1.1.5 — configure services to send notifications through SNS.
</details>

### Q47. (Three-tier app) Investigate a recurring incident

The three-tier application has recurring latency incidents. The team wants an AI-assisted investigation that correlates CloudWatch telemetry, recent deployments and topology to suggest likely root causes, before an operator decides on a fix. Which in-scope service fits?

- **A.** AWS Trusted Advisor
- **B.** Amazon Inspector
- **C.** AWS Config advanced queries
- **D.** AWS DevOps Agent

<details><summary>Answer and explanations</summary>

**Correct: D.** AWS DevOps Agent investigates incidents across connected operational data and suggests root causes and mitigations for an operator to verify.

- **A:** Trusted Advisor runs best-practice checks; it does not investigate incidents.
- **B:** Inspector scans for vulnerabilities.
- **C:** Advanced queries inventory resource configuration but do not correlate telemetry to find causes.

**Objective:** SOA-C03 Skill 1.2.1 — analyze metrics and remediate using AWS services (AWS DevOps Agent).
</details>

### Q48. (Hybrid connectivity) Share subnets with application accounts

The networking account owns the application VPC. Application teams in other accounts must launch their own EC2 instances and RDS databases into its private subnets, while networking keeps control of routing and gateways. What should the networking account do?

- **A.** Create IAM roles in the networking account for the application teams to launch resources there
- **B.** Share the subnets with the application accounts through AWS RAM (VPC sharing)
- **C.** Peer a new VPC in each application account with the application VPC
- **D.** Attach each application account's VPC to the transit gateway

<details><summary>Answer and explanations</summary>

**Correct: B.** VPC sharing lets participant accounts create resources in shared subnets, while the owner keeps managing the VPC, route tables and gateways.

- **A:** The resources would then belong to the networking account, which breaks account ownership and billing separation.
- **C:** Peering connects separate VPCs; the teams would not be launching into the shared subnets.
- **D:** Attachments connect separate VPCs; they do not let accounts use the same subnets.

**Objective:** SOA-C03 Skill 3.1.4 — share resources across accounts (AWS RAM).
</details>

---

## 8. Review method and objective crosswalk

After answering, record each miss with its hidden objective tag. Return to the corresponding module, explain why the selected distractor fails, and retry the question later without looking at the answer. A miss caused by confusing two valid services is different from a miss caused by not knowing a service's behavior.

The mixed set samples the official objectives; it does not claim to test every service, task statement, or possible exam question. Use the official exam guides as the scope authority:

- [SOA-C03 exam guide](https://docs.aws.amazon.com/aws-certification/latest/sysops-administrator-associate-03/sysops-administrator-associate-03.html)
- [SAA-C03 exam guide](https://docs.aws.amazon.com/aws-certification/latest/solutions-architect-associate-03/solutions-architect-associate-03.html)
