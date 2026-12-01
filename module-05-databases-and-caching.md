# Module 5 — Databases & Caching

**Covers:** `[SAA heavy]` + `[CloudOps moderate]` · **Est. time:** 6–7 hrs
**Diagrams:**
- [Database Selection Decision Tree](https://lucid.app/lucidchart/114125d4-7aa7-4368-992c-82245a4139d7/edit)
- [Multi-AZ vs Read Replicas](https://lucid.app/lucidchart/9c8ad705-4dc6-45e0-9ea5-d0b44e6d394a/edit)

---

## 1. The first fork: OLTP vs. OLAP

Before choosing a service, classify the workload.

- **OLTP (transactional)** — many small reads and writes against current data. Order processing, user accounts, inventory. → **RDS, Aurora, DynamoDB**
- **OLAP (analytical)** — scanning large volumes of history to aggregate. Dashboards, reporting, BI. → **Redshift, Athena, EMR**

**Putting an analytical query on RDS is one of the most common wrong answers on the exam.** When a scenario says "reporting queries are slowing down the production database," the answer is either a read replica (quick fix) or moving analytics to Redshift (proper fix) — never "add a bigger RDS instance."

---

## 2. Multi-AZ vs. read replicas — the most confused pair on the exam

**They solve different problems. They are not alternatives.**

| | Multi-AZ | Read replicas |
|---|---|---|
| **Purpose** | **Availability / DR** | **Read scaling** |
| Replication | **Synchronous** | **Asynchronous** |
| Standby readable? | **No** — serves zero traffic | **Yes** |
| Failover | **Automatic**, 60–120 sec | **None** — manual promotion only |
| Endpoint | Same DNS endpoint, repointed | Each replica has its **own** endpoint |
| Cross-Region | Multi-AZ is within a Region | **Cross-Region replicas supported** |
| Count | One standby | Up to 5 (RDS), 15 (Aurora) |

**How the exam signals each:**
- "must survive an Availability Zone failure" / "minimize downtime" / "automatic failover" → **Multi-AZ**
- "reporting queries slow the application" / "scale read traffic" / "reduce latency for users in another Region" → **read replica**
- Both stated → **deploy both**. This is frequently the correct answer and people miss it by treating them as either/or.

**Replica lag is real and testable.** Asynchronous replication means a replica may return slightly stale data. If a scenario demands strongly consistent reads, a read replica is the wrong answer.

**Multi-AZ also removes maintenance downtime** — patching and backups are taken against the standby.

---

## 3. RDS

Managed relational database supporting **MySQL, PostgreSQL, MariaDB, Oracle, SQL Server**, plus Aurora.

### What AWS manages vs. what you manage

AWS handles OS and engine patching, backups, and failover. **You still own** schema design, query tuning, IAM, security groups, and encryption choices. You have **no OS access** — if a scenario requires SSH to the database host or a custom engine plugin, RDS is out and EC2 is in.

### Backups

- **Automated backups** — daily snapshot plus transaction logs, enabling **point-in-time recovery** to any second within the retention window (1–35 days). Deleted when the instance is deleted (unless you take a final snapshot).
- **Manual snapshots** — kept until you delete them. Can be shared across accounts and copied across Regions.

"Restore to a specific point in time" → automated backups + PITR. "Keep a copy indefinitely / share with another account" → manual snapshot.

### Encryption

Set at creation using KMS. **You cannot encrypt an existing unencrypted RDS instance in place** — snapshot it, copy the snapshot with encryption enabled, restore from the copy. (Same shape as the EBS procedure in Module 4.)

### RDS Proxy

Pools and shares database connections. The answer when **Lambda functions exhaust database connections** — thousands of concurrent invocations each opening a connection will overwhelm RDS. RDS Proxy also improves failover time and supports IAM authentication.

### Other features

- **IAM database authentication** — connect using IAM credentials instead of passwords
- **Storage autoscaling** — grows the volume automatically as it fills
- **Performance Insights / CloudWatch Database Insights** — use database load and top SQL/resource views to identify bottlenecks; review Performance Insights proactive recommendations where available instead of changing capacity based on a single metric. See [RDS Database Insights](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PerfInsights.html) for current interface and feature details.
- **CloudWatch monitoring:** correlate `CPUUtilization`, `FreeableMemory`, `DatabaseConnections`, `FreeStorageSpace`, and read/write latency or IOPS with database load and query evidence before changing the instance class, storage, or query design.
- **RDS Custom** — for Oracle/SQL Server workloads needing OS and database-level access

---

## 4. Aurora

MySQL- and PostgreSQL-compatible, built for the cloud.

### Architecture — this is what makes the questions

- **Storage is decoupled from compute.** A shared, distributed storage volume keeps **6 copies of your data across 3 Availability Zones**.
- Storage **grows automatically** in 10 GB increments up to 128 TB. No provisioning.
- Self-healing — bad blocks are repaired continuously.
- Tolerates losing **2 copies without affecting writes**, and **3 without affecting reads**.

### Endpoints — worth memorizing

| Endpoint | Points to |
|---|---|
| **Cluster (writer)** | The current primary. Follows failover automatically |
| **Reader** | Load-balances across all read replicas |
| **Custom** | A subset of instances you define (e.g. analytics-only) |
| **Instance** | One specific instance. Rarely the right answer |

Aurora replicas are **readable and act as automatic failover targets**, which is why Aurora blurs the Multi-AZ / read-replica distinction — one feature covers both needs.

### Aurora variants

- **Aurora Serverless v2** — scales capacity in fine-grained increments, including for steady workloads. "Unpredictable or intermittent database usage."
- **Aurora Global Database** — one primary Region, up to 5 secondary Regions, typically **under 1 second** replication lag, cross-Region failover in **under a minute**. The answer for "global reads with low latency" and "Region-level disaster recovery with low RTO."
- **Aurora Multi-Master** — multiple write nodes, for continuous write availability.
- **Backtrack** — rewind the cluster in place to a prior point without a restore.

---

## 5. DynamoDB

Serverless key-value and document database. Single-digit millisecond latency at any scale.

### Data model

- **Partition key** alone, or **partition key + sort key** (composite).
- **Partition key choice determines performance.** Low-cardinality keys create hot partitions. "Uneven performance / throttling on one partition" → poor partition key design.
- Items up to **400 KB**. Larger objects go in S3 with a pointer stored in DynamoDB.

### Capacity modes

| Mode | Billing | Use when |
|---|---|---|
| **On-demand** | Per request | Unpredictable, spiky, new applications, or "no capacity planning" |
| **Provisioned** | Per RCU/WCU per hour | Predictable, steady traffic — cheaper at consistent load. Add auto scaling |

### Indexes — a reliable exam question

| | Local Secondary Index (LSI) | Global Secondary Index (GSI) |
|---|---|---|
| Partition key | **Same** as the table | **Different** |
| When created | **Only at table creation** | **Any time** |
| Consistency | Supports strongly consistent reads | **Eventually consistent only** |
| Capacity | Shares the table's | **Has its own** |

**"Only at table creation" is the tell.** If a scenario needs a new access pattern on an existing table, it must be a **GSI** — an LSI is impossible.

### Features

- **DAX** — an in-memory cache purpose-built for DynamoDB, taking reads from milliseconds to **microseconds**. "Sub-millisecond reads on DynamoDB" → **DAX, not ElastiCache.**
- **Streams** — an ordered change log, consumable by Lambda. The basis for event-driven patterns, replication, and aggregation.
- **Global Tables** — multi-Region, multi-active replication. "Low-latency global reads and writes."
- **TTL** — automatic expiry of items. "Delete session data after 24 hours" without a cleanup job.
- **Transactions** — ACID across multiple items and tables.
- **PITR** — restore to any second in the last 35 days.

### Read consistency

Eventually consistent by default (cheaper, faster). Strongly consistent reads cost twice as much and have slightly higher latency. **Global Secondary Indexes cannot do strongly consistent reads at all.**

---

## 6. ElastiCache and caching strategy

### Redis vs. Memcached

| | Redis | Memcached |
|---|---|---|
| Data structures | Lists, sets, sorted sets, hashes | Strings only |
| **Persistence** | **Yes** (snapshots, AOF) | **No** |
| **Replication / HA** | **Yes**, Multi-AZ with failover | **No** |
| Multi-threaded | No | **Yes** |
| Pub/Sub, geospatial, Lua | Yes | No |

**Redis is the default answer.** Memcached only wins when the scenario explicitly wants a simple, multi-threaded, purely ephemeral cache with no HA requirement.

**MemoryDB for Redis** is different again — a **durable** in-memory *primary database*, not a cache. "Microsecond reads and single-digit millisecond writes as the system of record" → MemoryDB.

### Caching strategies

- **Lazy loading (cache-aside)** — check the cache; on a miss, read the database and populate. Only requested data is cached, but the first request is always slow and data can go stale.
- **Write-through** — write to the cache and database together. Data is never stale, but you cache data that may never be read, and there's write latency.
- **TTL** on entries mitigates staleness in both.

### Where to cache — the layers

| Layer | Service | Caches |
|---|---|---|
| Edge | **CloudFront** | Static content near users |
| Application | **ElastiCache** | Session state, computed results, DB query results |
| DynamoDB | **DAX** | DynamoDB item and query results |
| API | **API Gateway caching** | API responses |

**Session state** deserves special note: storing sessions in ElastiCache (or DynamoDB) is how you make an application tier **stateless**, which is what lets an ASG add and remove instances freely. The alternative — sticky sessions on the load balancer — works but undermines even distribution. When a question asks how to scale a web tier that currently keeps sessions in memory, the answer is externalize them.

---

## 7. Analytics services

| Service | What it is | The tell |
|---|---|---|
| **Redshift** | Columnar petabyte-scale data warehouse | "data warehouse," "complex analytical queries," "BI dashboards" |
| **Redshift Spectrum** | Query S3 directly from Redshift | Combine warehouse data with a data lake |
| **Athena** | Serverless SQL directly over S3 | "no infrastructure," "occasional queries," "query logs in S3" |
| **EMR** | Managed Hadoop/Spark | "Spark," "Hadoop," "custom big data frameworks" |
| **Glue** | Serverless ETL + Data Catalog | "ETL," "schema discovery," "crawl and catalog" |
| **AWS Quick (Quick Sight)** | BI visualization and dashboards (the SAA-C03 guide may call this **Amazon Quick**) | "dashboards for business users" |
| **OpenSearch** | Search and log analytics | "full-text search," "log analytics," "operational dashboards" |

**Athena vs. Redshift** is the pair to get right: Athena is serverless, pay-per-query-scanned, ideal for **infrequent** queries over S3. Redshift requires a provisioned cluster and wins for **sustained, complex** analytical workloads. "Occasionally query logs stored in S3 with no infrastructure to manage" → **Athena**.

**Current naming:** AWS documentation describes **AWS Quick** as the current service and **Quick Sight** as its data-visualization feature, evolved from Amazon QuickSight. Recognize the exam-guide term **Amazon Quick** and the older **QuickSight** name; the visualization use case maps to Quick Sight. See [What is AWS Quick?](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html).

---

## 8. Discriminators — quick recall

| If the scenario says… | The answer is… |
|---|---|
| Must survive an AZ failure, automatic failover | **Multi-AZ** |
| Reporting queries slowing the app | **Read replica** |
| Both of the above | **Both** |
| Restore to a specific moment last Tuesday | **PITR from automated backups** |
| Keep a database copy indefinitely | **Manual snapshot** |
| Lambda exhausting database connections | **RDS Proxy** |
| Needs OS access to the database host | **EC2, not RDS** |
| Global reads, RPO near zero, fast Region failover | **Aurora Global Database** |
| Intermittent, unpredictable database usage | **Aurora Serverless v2** |
| Millions of requests/sec, no capacity planning | **DynamoDB on-demand** |
| Sub-millisecond reads on DynamoDB | **DAX** |
| New access pattern on an existing DynamoDB table | **GSI** (an LSI is impossible) |
| Automatically expire session records | **DynamoDB TTL** |
| Multi-Region active-active NoSQL | **DynamoDB Global Tables** |
| Cache needing persistence and failover | **ElastiCache for Redis** |
| Simple multi-threaded ephemeral cache | **Memcached** |
| In-memory *primary* database, durable | **MemoryDB** |
| Make the web tier stateless | **Externalize sessions to ElastiCache/DynamoDB** |
| Occasional SQL over S3, no infrastructure | **Athena** |
| Sustained complex BI over structured data | **Redshift** |
| MongoDB workload | **DocumentDB** |
| Cassandra workload | **Keyspaces** |
| Relationships, fraud rings, recommendations | **Neptune** |
| Immutable verifiable audit trail | **QLDB** |

---

## 9. Scenario drills

---

**Q1.** An application uses RDS for MySQL. Business reporting queries run during the day and slow down customer transactions. The database must also survive the loss of an Availability Zone. What should be implemented?

- **A.** Enable Multi-AZ and add a read replica, directing reporting queries to the replica
- **B.** Enable Multi-AZ
- **C.** Add a read replica and direct reporting queries to it
- **D.** Increase the instance size

<details><summary>Answer</summary>

**A.** Two separate requirements are stated, and they need two different features. Multi-AZ delivers AZ resilience; the read replica offloads reporting.

- **B** — the standby in a Multi-AZ deployment is **not readable**. It does nothing whatsoever for the reporting load.
- **C** — solves reporting but leaves the database exposed to an AZ failure. Read replicas do not fail over automatically.
- **D** — a bigger instance postpones the problem, costs more, and provides no AZ resilience.

**Pattern:** when a question states two requirements, check whether one answer covers both. Here none does, so the combined answer wins.
</details>

---

**Q2.** A DynamoDB table has been in production for a year. A new feature requires querying items by an attribute that is not the partition key or sort key. What should be created?

- **A.** A new table with the attribute as the partition key
- **B.** A Local Secondary Index
- **C.** Enable DynamoDB Streams
- **D.** A Global Secondary Index

<details><summary>Answer</summary>

**D.** GSIs use a different partition key and, critically, **can be created at any time** on an existing table.

- **A** — duplicating the table creates a consistency problem and doubles storage. A GSI is the native solution.
- **B** — LSIs can only be created **at table creation**. The table is a year old, so this is impossible, not merely suboptimal.
- **C** — Streams capture changes for downstream processing; they don't provide a query access pattern.

**Pattern:** "existing table" plus "new access pattern" eliminates LSI on timing alone. That single fact answers the question.
</details>

---

**Q3.** A serverless application uses hundreds of concurrent Lambda functions that connect to an RDS PostgreSQL database. The database is running out of available connections. What should be implemented?

- **A.** Enable Multi-AZ
- **B.** Add a read replica
- **C.** Use RDS Proxy between Lambda and the database
- **D.** Increase the RDS instance size

<details><summary>Answer</summary>

**C.** RDS Proxy pools and reuses connections, so hundreds of Lambda invocations share a small pool rather than each opening its own. It also improves failover time.

- **A** — Multi-AZ is about availability and has no bearing on connection limits.
- **B** — a read replica helps read throughput, not connection exhaustion, and writes still hit the primary.
- **D** — a larger instance raises the connection limit somewhat, but Lambda concurrency can scale far faster than instance size. It treats the symptom expensively.

**Pattern:** "Lambda" plus "database connections" is RDS Proxy's signature use case.
</details>

---

**Q4.** A gaming leaderboard requires microsecond read latency and must retain data durably as the system of record. Which service fits?

- **A.** ElastiCache for Memcached
- **B.** Amazon MemoryDB for Redis
- **C.** DynamoDB with DAX
- **D.** ElastiCache for Redis

<details><summary>Answer</summary>

**B.** MemoryDB is a durable in-memory database — microsecond reads with the durability needed to serve as the system of record, and it supports Redis sorted sets, which is exactly the leaderboard data structure.

- **A** — Memcached has no persistence and no sorted sets, failing both requirements.
- **C** — DAX delivers microsecond reads, but the durable store behind it is DynamoDB, and DynamoDB has no native sorted-set semantics for ranked leaderboards.
- **D** — ElastiCache for Redis is a **cache** sitting in front of a database. It can persist snapshots but isn't intended as the primary durable store.

**Pattern:** "in-memory" plus "system of record / durable primary" is MemoryDB. Without the durability requirement, ElastiCache would be right.
</details>

---

**Q5.** A company needs a relational database serving users in North America and Europe with low read latency in both, and must be able to fail over to Europe within a minute if the primary Region fails. What should be used?

- **A.** RDS with a cross-Region read replica
- **B.** DynamoDB Global Tables
- **C.** Aurora Global Database
- **D.** RDS Multi-AZ in both Regions

<details><summary>Answer</summary>

**C.** Aurora Global Database replicates to secondary Regions with typically sub-second lag, serves local low-latency reads, and promotes a secondary Region in under a minute.

- **A** — an RDS cross-Region replica works for reads, but promotion is manual and slower, making the one-minute RTO unrealistic.
- **B** — DynamoDB is NoSQL. The question specifies **relational**.
- **D** — Multi-AZ operates *within* a Region. Two independent Multi-AZ deployments aren't replicating to each other at all.

**Pattern:** "relational" plus "multi-Region" plus "fast failover" is Aurora Global Database's exact positioning.
</details>

---

**Q6.** An application stores user session data in memory on EC2 instances behind an ALB. When the Auto Scaling group scales in, users are logged out. What is the best solution?

- **A.** Store session data in ElastiCache
- **B.** Increase the instance size so fewer instances are needed
- **C.** Disable scale-in on the Auto Scaling group
- **D.** Enable sticky sessions on the ALB

<details><summary>Answer</summary>

**A.** Externalizing sessions makes the application tier stateless, so any instance can serve any user and instances can come and go freely.

- **B** — fewer, larger instances still lose sessions when any one is replaced.
- **C** — disabling scale-in defeats the purpose of auto scaling and wastes money.
- **D** — sticky sessions bind a user to one instance. When that instance is terminated the session is still lost, and it also skews load distribution.

**Pattern:** "sessions lost on scale-in" → externalize state. This connects Module 3's ASG material to caching, and the exam likes crossing those boundaries.
</details>

---

**Q7.** A company occasionally needs to run SQL queries against several terabytes of log files stored in S3. Queries run a few times a month. There is no team available to manage infrastructure. What should be used?

- **A.** Amazon EMR with a persistent cluster
- **B.** Load the data into Amazon Redshift
- **C.** An RDS instance with the logs imported
- **D.** Amazon Athena

<details><summary>Answer</summary>

**D.** Athena queries S3 directly with no infrastructure, and bills per terabyte scanned — ideal for infrequent queries.

- **A** — a persistent EMR cluster carries both cost and management overhead, contradicting the stated constraint.
- **B** — a Redshift cluster runs (and bills) continuously, which is poor value for a few queries a month, plus loading terabytes is an ETL project.
- **C** — RDS is transactional, not suited to scanning terabytes of logs, and would require importing everything first.

**Pattern:** "occasionally," "in S3," "no infrastructure to manage" is the Athena triad. Change it to "continuous complex BI" and the answer becomes Redshift.
</details>

---

**Q8.** A DynamoDB table experiences throttling. CloudWatch shows that consumed capacity is well below provisioned capacity overall, but one partition is receiving most of the traffic. What is the cause?

- **A.** The table needs a Local Secondary Index
- **B.** The partition key has low cardinality, creating a hot partition
- **C.** Provisioned capacity is set too low
- **D.** Eventually consistent reads are enabled

<details><summary>Answer</summary>

**B.** DynamoDB distributes capacity across partitions. A low-cardinality partition key concentrates traffic on a few partitions, which throttle while the table as a whole looks under-utilized.

- **A** — an index adds an access pattern; it doesn't redistribute traffic across the base table's partitions.
- **C** — total consumed capacity is below provisioned, so the aggregate limit isn't the constraint. Raising it wastes money without fixing the skew.
- **D** — eventually consistent reads consume *less* capacity than strongly consistent ones. They'd reduce throttling, not cause it.

**Pattern:** "throttling despite low overall utilization" is always partition key design. The fix is a higher-cardinality key or write sharding.
</details>

---

## 10. Before you move on — self-check

- [ ] Multi-AZ vs. read replica — purpose, replication type, failover behavior for each
- [ ] Is the Multi-AZ standby readable?
- [ ] What does "replica lag" rule out?
- [ ] How many copies of data does Aurora keep, and across how many AZs?
- [ ] Name Aurora's four endpoint types
- [ ] LSI vs. GSI — the timing difference and why it decides questions
- [ ] When is DAX correct instead of ElastiCache?
- [ ] Redis vs. Memcached — three deciding factors
- [ ] What makes MemoryDB different from ElastiCache?
- [ ] Lazy loading vs. write-through — the tradeoff
- [ ] Athena vs. Redshift — the two deciding factors
- [ ] What do RDS Performance Insights/Database Insights show, and what is the current AWS Quick/Quick Sight terminology?
- [ ] What causes DynamoDB throttling at low overall utilization?
- [ ] How do you encrypt an existing unencrypted RDS instance?

---

**Next:** Module 6 — Decoupling & Event-Driven Architecture (SQS, SNS, EventBridge, Kinesis, Step Functions).
