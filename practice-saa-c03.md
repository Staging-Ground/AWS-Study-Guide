# SAA-C03 Domain Practice — AWS Certified Solutions Architect – Associate

This original practice set is organized by the current SAA-C03 exam domains. It is not an exam dump or a substitute for the official exam guide. Questions use exam-style architecture scenarios; there are no labs or hands-on tasks.

The number of questions per domain roughly follows the official weights (30 / 26 / 24 / 20%). Wrong answers are written to be plausible: each one is something a candidate with partial knowledge might pick, and the explanation says why it fails. Several questions are **Select TWO**, as on the real exam.

**How to use it:** answer every question in a domain before opening any answers. Read for the constraint words ("least operational overhead", "most cost-effective", "minimum"). They usually decide between two answers that would both work.

## Domain 1 — Design Secure Architectures (30%)

### Q1. Cross-account bucket access (Select TWO)

An application in Account A uses an IAM role to read objects under one prefix in a private S3 bucket owned by Account B. The bucket uses the default Object Ownership setting (ACLs disabled) and SSE-S3 encryption. Which TWO configurations are required?

- **A.** An AWS RAM resource share in Account B that shares the bucket with Account A
- **B.** An identity policy on the role in Account A that allows `s3:GetObject` on the prefix
- **C.** A permissions boundary on the role that allows `s3:GetObject` on the prefix
- **D.** An object ACL in Account B that grants the Account A role read access
- **E.** A bucket policy in Account B that allows the Account A role `s3:GetObject` on the prefix

<details><summary>Answer and explanations</summary>

**Correct: B and E.** Cross-account access needs an allow on both sides: the caller's identity policy and the resource owner's bucket policy. If the objects used SSE-KMS, the key policy would also need to allow the role.

- **A:** S3 buckets are not a resource type that RAM can share.
- **C:** A permissions boundary limits the maximum permissions a role can have; it never grants access by itself.
- **D:** ACLs are disabled under the default bucket-owner-enforced setting, and policies are the recommended mechanism anyway.

**Objective:** Task 1.1 — design secure access to AWS resources (cross-account access).
</details>

### Q2. Mobile users uploading to their own prefix

A mobile app lets users sign in with an email address or with Google. After sign-in, the app must upload photos directly to S3, and each user may write only under their own prefix. Which design fits?

- **A.** An API Gateway API key for each user, with a Lambda function that writes the uploads to S3
- **B.** IAM Identity Center with Google configured as the identity source
- **C.** A Cognito user pool for sign-in, plus a Cognito identity pool that issues temporary credentials scoped with a policy variable for the user's identity
- **D.** An IAM user for each app user, with access keys stored in the app

<details><summary>Answer and explanations</summary>

**Correct: C.** User pools authenticate app users, including through social providers. Identity pools exchange the resulting token for temporary AWS credentials, and a policy variable limits each user to their own prefix.

- **A:** API keys identify clients for usage plans; they do not authenticate users, and proxying uploads through Lambda adds cost and size limits.
- **B:** Identity Center is for workforce access to AWS accounts and applications, not for customers of a mobile app.
- **D:** Long-term keys embedded in an app leak, and IAM users do not scale to an app's user base.

**Objective:** Task 1.1 — design secure access for application users (Cognito).
</details>

### Q3. Configuration values and one rotating password

An application needs about 200 non-secret configuration values and one database password that must rotate automatically every 30 days. Which option is the most cost-effective?

- **A.** Parameter Store SecureString parameters for everything, with Parameter Store rotating the password
- **B.** Parameter Store for the configuration and Secrets Manager with rotation for the password
- **C.** Lambda environment variables encrypted with a customer managed KMS key
- **D.** Secrets Manager for all 201 values, with rotation enabled on the password

<details><summary>Answer and explanations</summary>

**Correct: B.** Standard parameters cost nothing to store, and Secrets Manager provides managed rotation where it is needed. You pay per secret for just the one.

- **A:** Parameter Store has no built-in rotation.
- **C:** Environment variables have no rotation and spread the configuration across functions.
- **D:** Secrets Manager charges per secret per month, so storing 200 non-secret values there adds cost for no benefit.

**Objective:** Task 1.3 — determine appropriate data security controls (secrets management).
</details>

### Q4. Abusive clients on a login page

A login endpoint served through CloudFront is being hit by individual IP addresses sending thousands of requests per minute. The company wants to limit each client's request rate to that path. What should it use?

- **A.** AWS Shield Advanced on the distribution
- **B.** Security group rules on the origin that deny the offending IP addresses
- **C.** Network ACL deny rules for the offending IP addresses in the origin's subnets
- **D.** A WAF rate-based rule scoped to the login path

<details><summary>Answer and explanations</summary>

**Correct: D.** Rate-based rules count requests per client IP (optionally scoped down to a path) and block clients above the limit.

- **A:** Shield Advanced focuses on DDoS protection and response; per-client rate limits for one path are configured in WAF.
- **B:** Security groups have no deny rules, and the origin sees CloudFront's addresses.
- **C:** Behind CloudFront, the origin sees CloudFront's IP addresses, not the clients'. NACLs also have a small rule limit.

**Objective:** Task 1.2 — design secure workloads (application-layer protection).
</details>

### Q5. Allow only two Regions

An organization must block use of every Region except `us-east-1` and `us-west-2` in all member accounts. Global services such as IAM and CloudFront must keep working. What should it implement?

- **A.** An SCP that denies actions when `aws:RequestedRegion` is not one of the two Regions, exempting global services through `NotAction`
- **B.** An AWS Config rule that flags resources created outside the two Regions
- **C.** A permissions boundary on every IAM role in every account that allows only the two Regions
- **D.** Disabling the other Regions in each account's settings

<details><summary>Answer and explanations</summary>

**Correct: A.** An SCP applies to every principal in member accounts, including administrators. The `NotAction` exemption keeps global services, whose calls resolve to `us-east-1`, working.

- **B:** Config detects violations after the fact; it does not prevent them.
- **C:** Boundaries must be attached to every role, and administrators could create roles without them.
- **D:** Only opt-in Regions can be disabled; Regions that are enabled by default cannot be turned off.

**Objective:** Task 1.1 — design multi-account security strategies (SCPs).
</details>

### Q6. Bucket reachable only through the VPC

A bucket holding sensitive data must be accessible only from the company's VPC through its S3 gateway endpoint. Even IAM administrators outside that path must be denied. What enforces this?

- **A.** A security group on the gateway endpoint that allows only the VPC CIDR
- **B.** S3 Block Public Access on the bucket and the account
- **C.** An endpoint policy on the gateway endpoint that allows access only to that bucket
- **D.** A bucket policy that denies requests not made through that `aws:SourceVpce`

<details><summary>Answer and explanations</summary>

**Correct: D.** A deny in the bucket policy applies to every principal and every network path, so requests that do not arrive through the endpoint fail.

- **A:** Gateway endpoints have no security groups; they work through route tables.
- **B:** Block Public Access stops anonymous and public grants, not authenticated principals with IAM permissions.
- **C:** An endpoint policy limits what can be reached *through* the endpoint; it does not stop access to the bucket over other paths.

**Objective:** Task 1.2 — design secure access through VPC endpoints.
</details>

### Q7. Keys under exclusive control

A regulator requires encryption keys to be stored in single-tenant hardware security modules under the company's exclusive control, with no AWS access to the key material. Which service meets this requirement?

- **A.** AWS KMS keys with imported key material
- **B.** AWS CloudHSM, or a KMS custom key store backed by it
- **C.** AWS Secrets Manager with a customer managed key
- **D.** AWS KMS customer managed keys with automatic rotation

<details><summary>Answer and explanations</summary>

**Correct: B.** CloudHSM gives you dedicated HSMs in your VPC whose keys only you manage. A KMS custom key store backed by CloudHSM keeps KMS integration while meeting the single-tenant requirement.

- **A:** Imported key material still lives in the shared KMS HSM fleet.
- **C:** Secrets Manager stores secrets encrypted by KMS; it is not an HSM.
- **D:** KMS uses AWS-managed, multi-tenant HSMs.

**Objective:** Task 1.3 — determine appropriate data security controls (key management).
</details>

### Q8. Workforce access to many accounts

500 employees whose identities live in an existing external identity provider need console and CLI access to 40 accounts in an AWS organization, with permissions managed centrally. What should the architect recommend?

- **A.** IAM Identity Center connected to the external identity provider, with permission sets assigned to groups per account
- **B.** SAML federation configured separately in each of the 40 accounts
- **C.** IAM users in each account, managed by a script from the identity provider's export
- **D.** A Cognito user pool federated with the identity provider

<details><summary>Answer and explanations</summary>

**Correct: A.** Identity Center federates with the existing identity provider once and assigns permission sets across the organization. It also issues temporary CLI credentials.

- **B:** Per-account SAML works, but 40 separate configurations are exactly the overhead Identity Center removes.
- **C:** This creates long-term credentials in every account and a synchronization problem.
- **D:** Cognito serves application end users, not workforce access to AWS accounts.

**Objective:** Task 1.1 — design secure access (federation, IAM Identity Center).
</details>

## Domain 2 — Design Resilient Architectures (26%)

### Q9. Messages processed twice

Workers poll an SQS standard queue. Processing a message takes up to 4 minutes, the queue's visibility timeout is 30 seconds, and many messages are processed more than once. What is the best fix?

- **A.** Enable long polling on the queue
- **B.** Add a dead-letter queue with a `maxReceiveCount` of 1
- **C.** Raise the visibility timeout above the maximum processing time, and keep processing idempotent
- **D.** Switch to a FIFO queue so each message is processed exactly once

<details><summary>Answer and explanations</summary>

**Correct: C.** A message becomes visible again when the timeout expires, so a second worker picks it up while the first is still processing it. The timeout must cover processing time. Standard queues can still deliver occasional duplicates, which is why idempotency matters.

- **A:** Long polling reduces empty responses; it does not affect redelivery.
- **B:** This would move every message that is redelivered once to the DLQ, which is data loss for normal slow processing.
- **D:** FIFO deduplication applies to sends within a 5-minute window. A message whose visibility timeout expires is still redelivered.

**Objective:** Task 2.1 — design scalable and loosely coupled architectures (SQS).
</details>

### Q10. One event, several independent consumers

Each order event must be processed by billing, shipping and analytics. Each consumer must receive every event and retry failures independently, and adding a consumer later must not require changes to the producer. Which design fits?

- **A.** Send events to one SQS queue that all three consumers poll
- **B.** Have the producer write each event to three SQS queues
- **C.** Have the producer start a Step Functions workflow with a Parallel state for the three consumers
- **D.** Publish to an SNS topic, with an SQS queue per consumer subscribed to the topic

<details><summary>Answer and explanations</summary>

**Correct: D.** SNS-to-SQS fanout gives every consumer its own durable copy and its own retry behavior. New consumers simply subscribe. EventBridge with one rule per consumer is an equivalent pattern.

- **A:** Each SQS message goes to one consumer, so the three would split the events rather than each receive all of them.
- **B:** This works today, but every new consumer requires a producer change.
- **C:** The producer becomes coupled to the workflow, and one consumer's failure handling is tied to the others'.

**Objective:** Task 2.1 — design loosely coupled architectures (fanout).
</details>

### Q11. Cross-Region relational DR in seconds

A relational database needs cross-Region disaster recovery with an RPO of about 1 second and recovery in about a minute. The second Region should also serve local read traffic. Which solution fits?

- **A.** Aurora Global Database
- **B.** Automated snapshots copied to the second Region every hour
- **C.** DynamoDB global tables
- **D.** An RDS cross-Region read replica

<details><summary>Answer and explanations</summary>

**Correct: A.** Aurora Global Database replicates storage across Regions with typical lag under a second, and a secondary Region can be promoted in about a minute. Secondary clusters serve reads.

- **B:** Hourly snapshots mean an RPO of up to an hour, and restoring takes far longer than a minute.
- **C:** Global tables are DynamoDB, which is not relational.
- **D:** Replica lag varies with load, and promotion is slower, so it does not reliably meet these targets.

**Objective:** Task 2.2 — design highly available and fault-tolerant architectures (cross-Region databases).
</details>

### Q12. DR on a budget

A workload's RTO is 4 hours and its RPO is 24 hours. Leadership wants the lowest-cost DR strategy that meets these targets. Which strategy fits?

- **A.** Warm standby
- **B.** Multi-site active/active
- **C.** Backup and restore
- **D.** Pilot light

<details><summary>Answer and explanations</summary>

**Correct: C.** Hours-level RTO and a daily RPO are what backup and restore delivers, and it has almost no standing cost in the recovery Region.

- **A:** Warm standby costs more again, because a scaled-down copy of the application is always running.
- **B:** Active/active is the most expensive option and far exceeds the requirements.
- **D:** Pilot light meets the targets, but it pays for continuous data replication the RPO does not require.

**Objective:** Task 2.2 — design architectures that meet recovery objectives.
</details>

### Q13. Sorry page when the primary fails

A site's primary deployment runs behind an ALB in `us-east-1`. If the ALB has no healthy targets, users should see a static maintenance page hosted in S3. How should Route 53 be configured?

- **A.** Multivalue answer routing that returns both endpoints
- **B.** Failover routing: a primary alias record to the ALB with Evaluate Target Health enabled, and a secondary alias record to the S3 website
- **C.** Geolocation routing with the S3 website as the default record and the ALB for every listed country
- **D.** Latency routing between the ALB and the S3 website endpoint

<details><summary>Answer and explanations</summary>

**Correct: B.** Failover routing answers with the secondary only when the primary is unhealthy. Evaluate Target Health makes the alias record inherit the ALB's target health, so no separate health check is needed.

- **A:** Multivalue routing returns several IP addresses for simple records; it cannot alias to an ALB or an S3 website.
- **C:** Geolocation chooses by user location, not by health.
- **D:** Latency routing would send some users to the maintenance page even while the primary is healthy.

**Objective:** Task 2.2 — design highly available architectures (Route 53 failover).
</details>

### Q14. Users logged out on scale-in

Users of a web application are logged out whenever the Auto Scaling group scales in, even though sticky sessions are enabled on the ALB. Sessions are stored in instance memory. What is the best fix?

- **A.** Replace the ALB with an NLB and rely on source-IP affinity
- **B.** Increase the target group's deregistration delay
- **C.** Move session data to ElastiCache or DynamoDB
- **D.** Increase the stickiness duration on the target group

<details><summary>Answer and explanations</summary>

**Correct: C.** Moving session state out of the instances makes the tier stateless, so terminating an instance no longer loses sessions.

- **A:** Affinity by source IP has the same problem and also loses the ALB's HTTP features.
- **B:** A longer delay lets in-flight requests finish, but the session data is still lost when the instance terminates.
- **D:** Stickiness keeps sending users to the same instance; it cannot help once that instance is gone.

**Objective:** Task 2.1 — design scalable architectures (stateless tiers).
</details>

### Q15. Availability and reporting (Select TWO)

An RDS for MySQL database in a Multi-AZ DB instance deployment must fail over automatically if an AZ fails. Separately, heavy reporting queries are slowing down the primary, and the reports can tolerate a few seconds of lag. Which TWO elements should the architecture include?

- **A.** Keep the Multi-AZ deployment for automatic failover
- **B.** Scale the primary to a larger instance class
- **C.** Add a read replica and point the reporting tool at its endpoint
- **D.** Add RDS Proxy in front of the primary for the reporting tool
- **E.** Point the reporting tool at the Multi-AZ standby instance

<details><summary>Answer and explanations</summary>

**Correct: A and C.** Multi-AZ provides availability and read replicas provide read scaling. These are different problems with different tools.

- **B:** A larger instance absorbs the load for a while at higher cost, but the reports still compete with production traffic.
- **D:** RDS Proxy pools connections; the queries still run on the primary.
- **E:** The standby in a Multi-AZ DB *instance* deployment cannot be read. (Multi-AZ DB *clusters* have readable standbys, but that is a different deployment option.)

**Objective:** Task 2.2 — design highly available and scalable database architectures.
</details>

## Domain 3 — Design High-Performing Architectures (24%)

### Q16. Global users, static and dynamic content

Users worldwide download static assets from an S3 bucket and call a dynamic API, both hosted in one Region. The company wants lower latency for both with one service. What should it use?

- **A.** AWS Global Accelerator in front of both the bucket and the API
- **B.** S3 Transfer Acceleration for the assets and the API
- **C.** S3 Cross-Region Replication to several Regions, plus Route 53 latency routing for both the assets and the API
- **D.** One CloudFront distribution with S3 and API origins, caching only the static content

<details><summary>Answer and explanations</summary>

**Correct: D.** CloudFront caches the static content at the edge. Dynamic requests also benefit, because they enter at a nearby edge location and travel the AWS backbone over reused connections.

- **A:** Global Accelerator does not cache, and it cannot sit in front of an S3 bucket.
- **B:** Transfer Acceleration speeds up transfers to and from S3 only; it does nothing for the API.
- **C:** This speeds up the static assets at high operational cost and does nothing for the API.

**Objective:** Task 3.4 — determine high-performing network architectures (edge services).
</details>

### Q17. UDP game with static IPs

A multiplayer game uses UDP. Players are worldwide, partner firewalls need static IP addresses to allow, and failover between Regions must be fast. Which service fits?

- **A.** Amazon CloudFront
- **B.** AWS Global Accelerator
- **C.** An Application Load Balancer in each Region
- **D.** Route 53 latency routing to Network Load Balancers in each Region

<details><summary>Answer and explanations</summary>

**Correct: B.** Global Accelerator provides two static anycast IP addresses, carries TCP and UDP over the AWS network, and fails over between endpoints in seconds without waiting for DNS caches.

- **A:** CloudFront handles HTTP(S) and WebSocket, not raw UDP.
- **C:** ALBs are HTTP/HTTPS only.
- **D:** NLBs support UDP, but DNS-based routing provides no single static IP set, and failover waits on client DNS caching.

**Objective:** Task 3.4 — determine high-performing network architectures.
</details>

### Q18. Microsecond DynamoDB reads

A read-heavy DynamoDB application needs microsecond read latency for repeated reads, with minimal application changes beyond replacing the SDK client. What should the architect add?

- **A.** DynamoDB Accelerator (DAX)
- **B.** ElastiCache for Redis OSS with lazy-loading cache logic in the application
- **C.** Higher provisioned read capacity
- **D.** DynamoDB global tables

<details><summary>Answer and explanations</summary>

**Correct: A.** DAX is a DynamoDB-compatible, write-through cache. The application swaps in the DAX client and keeps its DynamoDB API calls.

- **B:** ElastiCache can reach similar latency, but the application must implement and maintain the caching logic itself.
- **C:** More capacity prevents throttling, but DynamoDB reads still take milliseconds.
- **D:** Global tables replicate across Regions; they do not change read latency within a Region.

**Objective:** Task 3.3 — determine high-performing database solutions (caching).
</details>

### Q19. Demanding single-volume database

A self-managed database on EC2 needs consistent sub-millisecond latency, very high IOPS and the highest durability EBS offers, all on one volume whose data must persist. Which storage fits?

- **A.** A gp3 EBS volume at its maximum provisioned IOPS
- **B.** Instance store NVMe volumes
- **C.** An st1 EBS volume
- **D.** An io2 Block Express EBS volume

<details><summary>Answer and explanations</summary>

**Correct: D.** io2 Block Express is designed for the most demanding databases, with sub-millisecond latency and 99.999% durability.

- **A:** gp3 is general purpose, with lower IOPS ceilings and 99.8–99.9% durability.
- **B:** Instance store is very fast but ephemeral, which fails the persistence requirement.
- **C:** st1 is an HDD type for sequential throughput, unsuitable for random database I/O.

**Objective:** Task 3.1 — determine high-performing storage solutions.
</details>

### Q20. HPC on data that lives in S3

A genomics workload needs a high-performance parallel file system for compute nodes. It should present datasets stored in S3, process them, and write results back to S3. Which service fits?

- **A.** FSx for Lustre linked to the S3 bucket
- **B.** Amazon EFS with Max I/O performance mode
- **C.** io2 EBS volumes with Multi-Attach
- **D.** FSx for Windows File Server

<details><summary>Answer and explanations</summary>

**Correct: A.** Lustre is built for parallel HPC throughput, and its S3 data repository integration imports objects as files and exports results back.

- **B:** EFS is a general shared file system with no S3 data repository integration, and it is not tuned for parallel HPC scratch workloads.
- **C:** Multi-Attach is limited to a small number of instances in one AZ and needs a cluster-aware file system.
- **D:** FSx for Windows provides SMB shares for Windows workloads.

**Objective:** Task 3.1 — determine high-performing storage solutions.
</details>

### Q21. Clickstream to Parquet in S3

Clickstream events must land in S3 as Parquet files, partitioned by date, within minutes, without the company running any consumer code or servers. Which service fits?

- **A.** An SQS queue with a Lambda function that writes each batch to S3
- **B.** Amazon Data Firehose with format conversion and dynamic partitioning
- **C.** Kinesis Data Streams with a consumer application on EC2 that writes Parquet
- **D.** AWS DMS with S3 as the target endpoint

<details><summary>Answer and explanations</summary>

**Correct: B.** Firehose (formerly Kinesis Data Firehose) is fully managed delivery. It can convert JSON to Parquet with a Glue table schema and partition by fields as it writes.

- **A:** This means writing custom code, and Lambda batches are small for efficient Parquet files.
- **C:** This works, but the company must build and run the consumer.
- **D:** DMS migrates databases; it is not an event-ingestion service.

**Objective:** Task 3.5 — determine high-performing data ingestion and transformation solutions.
</details>

### Q22. Tightly coupled HPC networking

A tightly coupled HPC application needs the lowest possible latency and the highest throughput between nodes. How should the instances be placed?

- **A.** In a partition placement group across three AZs
- **B.** Evenly across all AZs in the Region
- **C.** In a cluster placement group in a single AZ
- **D.** In a spread placement group

<details><summary>Answer and explanations</summary>

**Correct: C.** Cluster placement groups pack instances close together on the network for low latency and high throughput.

- **A:** Partition groups isolate failure domains for large distributed systems such as HDFS or Cassandra.
- **B:** Spreading across AZs adds inter-AZ latency.
- **D:** Spread groups place each instance on distinct hardware to reduce correlated failures, which works against low latency.

**Objective:** Task 3.2 — design high-performing and elastic compute solutions.
</details>

## Domain 4 — Design Cost-Optimized Architectures (20%)

### Q23. Lifecycle rule for tiny thumbnails

A bucket holds 50 million thumbnails averaging 16 KB, and they are rarely viewed after the first month. Finance proposes a lifecycle rule that moves them to S3 Standard-IA after 30 days to save money. What should the architect advise?

- **A.** Proceed: Standard-IA's per-GB rate is about half of Standard's
- **B.** Keep them in S3 Standard: Standard-IA bills each object as at least 128 KB, and the per-object transition charges would wipe out any saving
- **C.** Transition them to S3 Glacier Deep Archive instead, which has no minimum object size
- **D.** Use S3 Intelligent-Tiering so the objects move to cheaper tiers automatically

<details><summary>Answer and explanations</summary>

**Correct: B.** At 16 KB, each object would be billed as 128 KB in Standard-IA, eight times its size. Moving 50 million objects also costs tens of dollars in transition requests per million objects. New lifecycle rules skip objects under 128 KB by default for exactly this reason.

- **A:** The per-GB comparison ignores the minimum billable size, which dominates for small objects.
- **C:** Deep Archive adds about 40 KB of billed overhead per object, plus transition fees and slow, costly retrieval.
- **D:** Objects under 128 KB are never moved out of Intelligent-Tiering's frequent tier, so there is no saving. (They are not charged the monitoring fee either.)

**Objective:** Task 4.1 — design cost-optimized storage solutions.
</details>

### Q24. Seven-year compliance archive

Compliance logs must be kept for 7 years. They are almost never read, and retrieval within 48 hours is acceptable. Which storage class is the cheapest that meets the requirement?

- **A.** S3 One Zone-IA
- **B.** S3 Glacier Instant Retrieval
- **C.** S3 Glacier Deep Archive
- **D.** S3 Standard-IA

<details><summary>Answer and explanations</summary>

**Correct: C.** Deep Archive is the lowest-cost class. Standard retrievals complete within 12 hours and bulk retrievals within 48 hours.

- **A:** One Zone-IA costs more than Deep Archive and stores data in a single AZ, which is a poor fit for compliance records.
- **B:** Instant Retrieval costs several times more to store, to pay for millisecond access that is not needed.
- **D:** Standard-IA costs much more and is designed for data that needs immediate access.

**Objective:** Task 4.1 — design cost-optimized storage solutions.
</details>

### Q25. Commitment across EC2, Fargate and Lambda

A company has a steady baseline of compute use across EC2, Fargate and Lambda, and expects to change instance families and Regions over the next three years. Which purchase option should it evaluate?

- **A.** Compute Savings Plans
- **B.** EC2 Instance Savings Plans
- **C.** Regional Standard Reserved Instances
- **D.** Convertible Reserved Instances

<details><summary>Answer and explanations</summary>

**Correct: A.** Compute Savings Plans apply to EC2 in any family, size or Region, and to Fargate and Lambda.

- **B:** EC2 Instance Savings Plans are tied to one instance family in one Region and do not cover Fargate or Lambda.
- **C:** Reserved Instances apply only to EC2, and Standard RIs cannot change family.
- **D:** Convertible RIs can change family, but they still cover only EC2.

**Objective:** Task 4.2 — design cost-optimized compute solutions.
</details>

### Q26. Private traffic to S3 and DynamoDB

Instances in private subnets move about 20 TB a month to S3 and DynamoDB in the same Region through a NAT gateway. What is the most cost-effective change?

- **A.** Move the instances to public subnets and use the internet gateway
- **B.** Add interface VPC endpoints for S3 and DynamoDB
- **C.** Replace the NAT gateway with a NAT instance
- **D.** Gateway VPC endpoints for S3 and DynamoDB

<details><summary>Answer and explanations</summary>

**Correct: D.** Gateway endpoints have no hourly or per-GB charge and remove the NAT processing fee for this traffic. S3 and DynamoDB are the only services that offer them.

- **A:** Public subnets expose the instances.
- **B:** Interface endpoints work, but they charge per hour and per GB.
- **C:** A NAT instance costs less per GB but adds management work and a throughput ceiling, and still processes traffic that does not need NAT.

**Objective:** Task 4.4 — design cost-optimized network architectures.
</details>

### Q27. 300 TB and a slow link

A company must move 300 TB from its data center to S3 within three weeks, as a one-time migration. Its 500 Mbps internet link is shared with production traffic. What is the most cost-effective approach?

- **A.** Use AWS Snowball Edge Storage Optimized devices
- **B.** Order a 10 Gbps Direct Connect connection and transfer the data over it
- **C.** Upload with S3 Transfer Acceleration over the existing link
- **D.** Run AWS DataSync over the existing internet link

<details><summary>Answer and explanations</summary>

**Correct: A.** 300 TB over a fully used 500 Mbps link takes about 55 days, so no option using that link can meet three weeks. Snowball moves the data offline. (In real life, Snowball Edge closed to new customers in November 2025, but SAA-C03 still lists the Snow Family as in scope, so it remains the expected exam answer.)

- **B:** Direct Connect takes weeks to provision, and the port and setup costs are wasted on a one-time move.
- **C:** Transfer Acceleration cannot exceed the local link's bandwidth.
- **D:** DataSync is limited by the same link, and saturating it would hurt production.

**Objective:** Task 4.1 — design cost-optimized storage and data-transfer solutions.
</details>

### Q28. Spiky, often-idle relational workload

A new application with MySQL-compatible relational requirements has unpredictable spikes and sits idle for hours at a time. The company wants to avoid paying for peak capacity around the clock. Which database option fits?

- **A.** An RDS for MySQL instance with two read replicas
- **B.** A provisioned RDS for MySQL instance sized for the peak
- **C.** Aurora Serverless v2
- **D.** DynamoDB on-demand capacity mode

<details><summary>Answer and explanations</summary>

**Correct: C.** Aurora Serverless v2 scales capacity up and down in fine-grained steps with demand and can pause when idle, so you pay for what is used.

- **A:** Replicas add capacity and cost without removing the idle-time waste.
- **B:** Sizing for the peak means paying for idle capacity most of the time.
- **D:** DynamoDB is not relational, so it fails the MySQL-compatibility requirement.

**Objective:** Task 4.3 — design cost-optimized database solutions.
</details>
