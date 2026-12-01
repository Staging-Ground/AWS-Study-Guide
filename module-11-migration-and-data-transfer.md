# Module 11 — Migration, Data Transfer & Ingestion

**Covers:** `[SAA]` migration planning, data movement, and analytics ingestion; `[CloudOps]` selected transfer-performance and storage-operations objectives · **Est. time:** 4–5 hrs

**Official objective alignment**
- **SAA-C03:** Domain 3, Task 3.5 (data ingestion and transformation); Domain 4, Task 4.1 (storage, lifecycle, migration and transfer costs); selected Domain 1 and 2 security, replication, and recovery skills.
- **SOA-C03:** Domain 1, Tasks 1.3.3–1.3.4 (S3 transfer/performance strategies and shared-storage selection); related operational aspects of transfer monitoring and recovery. SOA-C03 emphasizes configuring and troubleshooting services, not designing hybrid networks.

> **Exam answer vs. real world (checked November 2026).** Several migration services changed after SAA-C03 was written, but the exam guide's in-scope list still names **AWS Snow Family, AWS Application Migration Service and AWS Application Discovery Service**. It does not name AWS Transform or AWS Data Transfer Terminal. **For SAA-C03, answer with the exam-era services.** The changes, so you are not surprised on the job:
>
> | Exam name | What changed | Current real-world option |
> |---|---|---|
> | AWS Snowball Edge (Snow Family) | Closed to new customers on November 7, 2025; Snowcone and Snowmobile were retired earlier | DataSync online, AWS Data Transfer Terminal for physical transfers, or partner solutions |
> | AWS Application Migration Service (MGN) | Renamed **AWS Transform MGN** in June 2026; same service and APIs | AWS Transform MGN |
> | AWS Migration Hub | Closed to new customers on November 7, 2025 | AWS Transform |
> | AWS DMS Fleet Advisor | Discontinued on May 20, 2026 | AWS Migration Evaluator for database assessment |
>
> SOA-C03 lists only **DataSync** under migration and transfer, so this module matters mostly for SAA.

---

## 1. Classify the migration before selecting a service

Migration questions become easier when you separate four decisions:

1. **What is moving?** Servers, database data/schema, files/objects, or an ongoing file-transfer workflow?
2. **How often?** One-time cutover, scheduled/recurring copy, or continuous hybrid access?
3. **What is the constraint?** Downtime, throughput, protocol compatibility, security, cost, or destination format?
4. **What is the desired change?** Move as-is, make a small platform change, or redesign the application?

### The 7 Rs

| Strategy | What changes | Typical signal |
|---|---|---|
| **Rehost** | Move the server as-is; optimize later | Fast migration, minimal application change |
| **Replatform** | Make limited optimizations while keeping the core architecture | Move a self-managed database to a managed database with modest changes |
| **Refactor / re-architect** | Redesign or substantially change the application | Need cloud-native scaling, resilience, or new capabilities |
| **Repurchase** | Replace the application with a different product, often SaaS | Stop maintaining the current application |
| **Retire** | Decommission an unused application | No business need remains |
| **Retain** | Keep the workload where it is for now | Dependencies, risk, or timing prevent migration |
| **Relocate** | Move a compatible environment with minimal change, commonly at the virtualization layer | Relocate a VMware environment rather than migrate individual applications |

These are **strategy labels**, not migration services. For example, choosing *rehost* does not by itself tell you which migration service to use.

---

## 2. Choose a server-migration approach

### AWS Application Migration Service (MGN)

**AWS Application Migration Service (MGN)** is the exam's answer for rehosting ("lift and shift") physical, virtual and cloud servers to AWS. It uses continuous block-level replication and launches converted EC2 instances for testing and cutover. In current AWS documentation, the same service is called **AWS Transform MGN**.

- Use it when the workload is a server and the priority is a low-change move with a short cutover.
- Replication is not the same as a tested recovery plan: validate boot, network, application dependencies, performance, and data consistency before cutover.
- Plan waves around application dependencies; moving a server does not automatically redesign its network or application.

### Discovery and migration tracking

Know these by role for the exam:

| Exam service | Role | Exam trigger phrase |
|---|---|---|
| **AWS Application Discovery Service** | Collects server configuration, utilization and network dependencies, using an agent or agentless collector | "Inventory on-premises servers and map their dependencies before planning migration waves" |
| **AWS Migration Hub** | Tracks migration status across tools in one place | "Single place to track the progress of a migration" |
| **AWS Migration Evaluator** | Builds a business case and projected AWS cost from on-premises utilization data | "Estimate the cost of running the current estate on AWS" |
| **AWS Application Migration Service** | Performs the move (rehost) | "Lift and shift servers with minimal downtime" |

Discovery and tracking never move the workload; only the migration service does. In real life, AWS Transform now covers discovery, wave planning and tracking, but SAA-C03 still uses the names above.

---

## 3. Move files and objects: DataSync, Storage Gateway, or Transfer Family?

| Requirement | Best-fit service | Why |
|---|---|---|
| Copy file or object data between on-premises storage and AWS storage; run one-time or scheduled transfers | **AWS DataSync** | Managed, high-speed transfer with integrity validation and task scheduling |
| Keep an on-premises application using familiar file, block, or tape interfaces while AWS backs the data | **AWS Storage Gateway** | Ongoing hybrid access with local caching or buffering, depending on gateway type |
| Give partners or internal users managed SFTP, FTPS, FTP, AS2, or browser-based transfer into S3/EFS | **AWS Transfer Family** | Managed protocol endpoints and user/workflow integration |
| Upload a very large dataset online over a supported network | **AWS DataSync** (or an appropriate direct network transfer) | Avoids shipping media and supports managed transfer operations |
| Move tens to hundreds of TB when the network cannot meet the deadline, or at a site with little or no connectivity | **AWS Snowball Edge** (exam answer) | Rugged storage device shipped to you, loaded locally and shipped back to AWS. Real world: closed to new customers; use Data Transfer Terminal or a partner instead |
| Accelerate long-distance uploads over the public internet into S3 | **S3 Transfer Acceleration** | Routes eligible uploads through an AWS edge location; it is not a general-purpose bulk migration service |

### DataSync

DataSync moves file/object data between supported on-premises or cloud storage and AWS storage such as S3, EFS, and FSx. It is useful for migrations, scheduled replication, archival, and transfer into AWS for processing.

- Use **DataSync** when the task is to copy or synchronize datasets.
- It can validate data integrity and automate transfer operations.
- It does not provide an end-user file share for ongoing application access; use Storage Gateway when that is the requirement.
- Consider network throughput, task scheduling, data validation, endpoint placement, and transfer costs.

### Storage Gateway

Storage Gateway connects an on-premises environment to AWS storage using familiar protocols. The exam discriminator is the interface and where the working data lives:

| Gateway type | Interface and purpose |
|---|---|
| **S3 File Gateway** | NFS/SMB file interface backed by S3 objects; local cache can provide low-latency access to recently used files |
| **Volume Gateway — cached** | iSCSI block volumes; primary data is in AWS with frequently accessed data cached locally |
| **Volume Gateway — stored** | iSCSI block volumes; primary data remains local and is asynchronously backed up to AWS |
| **Tape Gateway** | Virtual tape library for applications that still use tape-based backup workflows |

### Transfer Family

Choose Transfer Family when the requirement names a file-transfer protocol or partner workflow—such as SFTP/FTPS/FTP/AS2—and the data should land in S3 or EFS. It manages the transfer endpoint; it is not a general-purpose replacement for DataSync's bulk synchronization tasks.

---

## 4. Select online, physical, and network transfer paths

### Estimate whether the network is fast enough

For a first-order estimate:

```text
transfer time (seconds) ≈ data size in bits ÷ effective throughput in bits/second
```

Convert units consistently. For example, **100 TB** over a fully utilized **1 Gbit/s** connection takes about **222 hours (9.3 days)** in ideal conditions:

```text
100 TB × 8 ÷ 1 Gbit/s ≈ 800,000 seconds ≈ 222 hours
```

Real transfers take longer because of protocol overhead, shared bandwidth, retries, source read speed, and destination write limits. A deadline question should use *effective* throughput, not the advertised link rate.

### The bandwidth/deadline fork ⚔️

This is the classic SAA migration question. Work it in this order:

1. **Compute the network time** for the data size over the available bandwidth (subtract what production needs).
2. **If the network time fits the deadline**, transfer online: **DataSync** for file and object data, or **S3 Transfer Acceleration** for long-distance uploads directly into S3.
3. **If it does not fit**, or the site has poor connectivity, use **Snowball Edge** (exam answer). Add devices in parallel for larger datasets.
4. **If the requirement is ongoing, high-volume hybrid traffic** rather than a one-time move, use **Direct Connect** and run DataSync over it.

| Data | Link | Network time | Exam answer |
|---|---|---|---|
| 5 TB, one time | 1 Gbps | ~11 hours | DataSync |
| 300 TB, 3-week deadline | 500 Mbps shared | ~55 days | Snowball Edge |
| 50 TB per month, ongoing | to be provisioned | — | Direct Connect + DataSync |

Two traps: Direct Connect takes **weeks to provision**, so it is wrong for an urgent one-time move. Transfer Acceleration **cannot exceed the local link's bandwidth**.

### When to use each path

- **DataSync over the network:** online file/object copy, recurring transfer, integrity checks, and managed scheduling.
- **Direct Connect:** a dedicated network connection for sustained hybrid traffic or predictable throughput. It takes planning to establish, has port/data-transfer costs, and is **not encrypted by default**; add VPN encryption when required.
- **Site-to-Site VPN:** encrypted connectivity that can be established more quickly over the internet; throughput and latency are less predictable than a dedicated link.
- **Snowball Edge:** the exam answer for offline bulk transfer. Storage Optimized devices are for data transfer; Compute Optimized devices add edge compute. Data is encrypted on the device with KMS-managed keys. Real world: closed to new customers in November 2025.
- **AWS Data Transfer Terminal:** the current real-world physical option. You bring your own storage devices to an AWS location with a high-speed connection. It is not on the SAA-C03 service list.
- **S3 Transfer Acceleration:** consider for long-distance internet uploads to S3; compare the extra charge with the expected transfer benefit.

Do not treat Direct Connect as a data-migration service by itself: it supplies network connectivity. DataSync or another transfer mechanism still performs and validates the copy.

---

## 5. Migrate databases with DMS and schema conversion

### Separate schema conversion from data replication

| Need | Tool or capability |
|---|---|
| Assess and convert database schema/code for a different engine | **AWS DMS Schema Conversion** or, in older materials and supported workflows, **AWS Schema Conversion Tool (AWS SCT)** |
| Move database records to a target database | **AWS Database Migration Service (AWS DMS)** |
| Keep source and target synchronized while the application remains live | DMS full load followed by **change data capture (CDC)** |
| Assess database workloads and project their AWS cost | **AWS Migration Evaluator** (DMS Fleet Advisor, which some older material names, was discontinued in May 2026) |

**Homogeneous migration** keeps the same database engine; schema conversion is often unnecessary. **Heterogeneous migration** changes engine—for example, Oracle to PostgreSQL—and may require schema/code conversion before or alongside DMS data migration.

### A low-downtime migration sequence

1. Assess compatibility, schema differences, data volume, dependencies, and downtime tolerance.
2. Create and test the target database and network/security access.
3. Convert and validate schema where the target engine differs.
4. Run an initial full load; monitor task state, throughput, errors, and validation.
5. Apply ongoing changes with CDC while the source remains active.
6. Confirm replication lag is acceptable, pause source writes at the cutover point, and validate the target.
7. Redirect the application, monitor, and retain a tested rollback path until the cutover is accepted.

DMS can move data and keep changes synchronized; it does not automatically guarantee that application SQL, stored procedures, or behavior are compatible with the target engine.

---

## 6. Ingest and transform data for analytics

SAA-C03 Domain 3, Task 3.5 tests the fit between data volume/velocity, ingestion pattern, transformation, and destination.

| Requirement | Fit |
|---|---|
| Independent consumers need to process and replay a real-time stream | **Kinesis Data Streams** |
| Deliver streaming records to S3 or another supported destination with minimal shard management | **Amazon Data Firehose** (formerly Kinesis Data Firehose) |
| Discover schemas, catalog datasets, and run ETL/data-preparation jobs | **AWS Glue** |
| Query data already stored in S3 without managing a database | **Amazon Athena** |
| Move a file dataset into S3/EFS/FSx before analytics | **AWS DataSync** |
| Control fine-grained permissions over a data lake | **AWS Lake Formation** with IAM and S3 controls |

**Streams vs. delivery:** Data Streams retains records for independent consumers and replay. Firehose is a managed delivery path; it buffers and delivers records but is not a substitute for an independently consumed, replayable stream.

**Transfer vs. transform:** DataSync moves data; Glue discovers, prepares, and transforms it. A common pattern is DataSync or Kinesis into S3, Glue catalog/ETL, then Athena or another analytics service.

---

## 7. Cost, security, and cutover checks

- Compare transfer duration against the deadline and the cost of the network path, DataSync task, storage destination, and any request/retrieval fees.
- Use an appropriate S3 storage class and lifecycle policy after ingest; do not archive data that must be queried immediately without accounting for retrieval latency and charges.
- Encrypt data in transit and at rest. Scope IAM roles, endpoint policies, KMS key policies, and destination bucket/file-system policies to the migration.
- Track transfer progress, failures, and validation results. A successful copy command is not proof that the dataset is complete or application-ready.
- Plan a pilot and a rollback/cutover window. Keep source data until the target is validated and the recovery plan is accepted.

For SOA-C03, focus on the operational question: which metric, log, task status, network path, or permission would reveal why a transfer is slow or failing? Avoid spending disproportionate study time designing hybrid network topologies; that is outside the SOA-C03 target-candidate scope.

---

## 8. Scenario drills

### Q1. Nightly NFS copy to EFS

A company must copy changed files from an on-premises NFS server to Amazon EFS every night, with a managed schedule and verification that the copied data is intact. What should it use?

- **A.** AWS DataSync with a scheduled task and data verification enabled
- **B.** An S3 File Gateway mounted on the NFS server, with EFS as the gateway target
- **C.** AWS Transfer Family with an SFTP endpoint that writes to EFS
- **D.** A cron job that runs `rsync` over a Site-to-Site VPN to an EC2 instance that mounts EFS

<details><summary>Answer and explanations</summary>

**Correct: A.** DataSync supports NFS sources and EFS destinations, scheduled tasks, incremental transfers and integrity verification.

- **B:** S3 File Gateway stores files in S3, not EFS, and it serves ongoing hybrid access rather than scheduled copies.
- **C:** Transfer Family provides protocol endpoints for users and partners to push files; it does not pull from an NFS server on a schedule.
- **D:** This can work, but it is self-managed, with no managed scheduling, verification or monitoring.

**Objective:** SAA Task 3.5 — determine data transfer solutions.
</details>

### Q2. Partners who must keep using SFTP

A retailer's partners upload purchase files over SFTP using their existing clients and credentials. The retailer wants to retire its SFTP server and store incoming files in S3 without asking partners to change anything. What should it use?

- **A.** AWS DataSync with an SFTP source location
- **B.** An S3 File Gateway exposed to partners over SMB
- **C.** AWS Transfer Family with an SFTP endpoint backed by S3
- **D.** S3 presigned URLs sent to each partner for every upload

<details><summary>Answer and explanations</summary>

**Correct: C.** Transfer Family runs a managed SFTP endpoint backed by S3, so partner clients keep working once DNS points to the new endpoint.

- **A:** DataSync copies between storage locations on a schedule; it does not accept pushes from partners.
- **B:** Exposing an SMB share to external partners changes the protocol and is a poor security design.
- **D:** Presigned URLs require partners to change their tooling to HTTPS.

**Objective:** SAA Task 3.5 — select an appropriate data transfer service.
</details>

### Q3. Lift and shift with a short cutover

A company wants to move 200 VMware virtual machines to EC2 with no application changes and a cutover window of minutes per application. Which service best fits?

- **A.** AWS DMS for each application's data
- **B.** AWS DataSync for each VM's disk files
- **C.** VM Import/Export for each VM image
- **D.** AWS Application Migration Service

<details><summary>Answer and explanations</summary>

**Correct: D.** Application Migration Service replicates source servers continuously at the block level, so cutover only needs the final changes and a launch. (Current documentation calls it AWS Transform MGN.)

- **A:** DMS moves database data, not whole servers.
- **B:** Copying disk files produces no bootable EC2 instances and has no cutover process.
- **C:** VM Import/Export works on one-time image copies with no continuous replication, so the cutover takes far longer at this scale.

**Objective:** SAA migration — select a rehosting approach.
</details>

### Q4. Oracle to PostgreSQL

A company is moving from Oracle to Aurora PostgreSQL. It needs to convert schema objects and stored procedures, and keep data changes synchronized until cutover. Which approach is appropriate?

- **A.** Run an AWS DMS full-load task; DMS converts the schema and stored procedures automatically
- **B.** Convert the schema with DMS Schema Conversion (or AWS SCT), then run an AWS DMS task with full load plus change data capture
- **C.** Set up an Aurora PostgreSQL read replica of the Oracle database and promote it at cutover
- **D.** Take a native Oracle RMAN backup and restore it into Aurora PostgreSQL

<details><summary>Answer and explanations</summary>

**Correct: B.** A heterogeneous migration separates schema and code conversion from data movement. Full load plus CDC keeps the target current until cutover.

- **A:** DMS creates basic tables but does not convert stored procedures, views or other code objects.
- **C:** Aurora cannot be a replica of a different engine.
- **D:** Native backups restore only into the same engine.

**Objective:** SAA Task 4.3 — design cost-optimized database migration.
</details>

### Q5. Data that does not fit the network window

A research team must deliver 200 TB from a remote site to S3 within two weeks. The site's internet connection averages 200 Mbps. What is the most appropriate solution?

- **A.** S3 Transfer Acceleration over the internet connection
- **B.** AWS DataSync over the internet connection
- **C.** AWS Snowball Edge Storage Optimized devices
- **D.** A new Direct Connect connection from the site

<details><summary>Answer and explanations</summary>

**Correct: C.** 200 TB at 200 Mbps takes about 93 days, far beyond two weeks, so the data must move offline. Snowball Edge is the exam answer. (In real life it is closed to new customers; use AWS Data Transfer Terminal or a partner.)

- **A:** Transfer Acceleration improves long-distance paths but cannot exceed the local bandwidth.
- **B:** DataSync is limited by the same 200 Mbps link.
- **D:** Direct Connect takes weeks to provision and may not be available at a remote site.

**Objective:** SAA Task 4.1 — select a data transfer method that meets workload constraints.
</details>

### Q6. Low-latency SMB share backed by S3

An on-premises application needs a low-latency SMB file share. The organization wants the files stored durably in S3, with frequently used data cached locally. What fits?

- **A.** Volume Gateway in cached mode
- **B.** Amazon FSx for Windows File Server in the nearest Region
- **C.** AWS DataSync scheduled every 15 minutes
- **D.** Amazon S3 File Gateway

<details><summary>Answer and explanations</summary>

**Correct: D.** S3 File Gateway presents NFS or SMB shares on premises, stores files as S3 objects and caches recent data locally.

- **A:** Volume Gateway presents iSCSI block volumes, not a file share, and its data is not accessible as S3 objects.
- **B:** FSx for Windows provides SMB, but it lives in AWS, so on-premises access crosses the WAN without a local cache. (FSx File Gateway would add the cache.)
- **C:** DataSync copies data; it does not present a share the application can use.

**Objective:** SAA Task 3.1 — select a hybrid storage solution.
</details>

### Q7. Several consumers and replay

Several independent applications must consume the same event stream, and after a bug fix the team must be able to reprocess the last 24 hours of events. Which service should ingest the events?

- **A.** Kinesis Data Streams
- **B.** An SQS standard queue
- **C.** An SNS standard topic
- **D.** Amazon Data Firehose

<details><summary>Answer and explanations</summary>

**Correct: A.** Data Streams retains records for a configurable period, and each consumer tracks its own position, so replay and independent consumers come built in.

- **B:** A message is deleted once a consumer processes it, so there is nothing to replay and no sharing between consumers.
- **C:** SNS delivers each message once to each subscriber and retains nothing.
- **D:** Firehose delivers to destinations; it keeps no stream that consumers can replay.

**Objective:** SAA Task 3.5 — design a streaming data architecture.
</details>

### Q8. Raw CSV to queryable Parquet

An analytics team lands CSV files in S3. It needs schema discovery, conversion to Parquet and a catalog that Athena can query, without managing servers. What should do this work?

- **A.** Amazon Data Firehose record format conversion
- **B.** AWS Glue crawlers, the Glue Data Catalog and Glue ETL jobs
- **C.** Amazon Athena CTAS queries run directly against the raw CSV, with no catalog
- **D.** Amazon EMR on EC2 with a Hive metastore

<details><summary>Answer and explanations</summary>

**Correct: B.** Glue is serverless. Crawlers infer schemas into the Data Catalog, which Athena uses, and Glue jobs convert the format.

- **A:** Firehose converts streaming records in flight; it does not process files already in S3.
- **C:** Athena needs a table definition in a catalog before it can query the CSV.
- **D:** EMR can do this, but you run and size clusters, which the requirement rules out.

**Objective:** SAA Task 3.5 — select data transformation and catalog services.
</details>

### Q9. Minimal-downtime cutover

A database migration must minimize downtime. The target database is already prepared, and the target must keep receiving ongoing source changes after the initial copy until cutover. What DMS configuration is needed?

- **A.** A full load plus change data capture (CDC) task
- **B.** A CDC-only task started before any data is loaded
- **C.** A full-load-only task, repeated nightly until cutover
- **D.** A full-load task with the target table preparation mode set to "Do nothing"

<details><summary>Answer and explanations</summary>

**Correct: A.** The initial full load copies existing data, then CDC applies ongoing changes until you stop writes and cut over.

- **B:** CDC-only replicates changes but never copies the existing data (unless it was loaded separately).
- **C:** Repeated full loads leave the target behind between runs, and each run gets longer as the data grows.
- **D:** Preparation mode controls how existing target tables are handled; it does not capture ongoing changes.

**Objective:** SAA Task 4.3 — migrate database data with a low-downtime cutover.
</details>

### Q10. Transfer time arithmetic

A team has 100 TB to transfer over a dedicated 1 Gbps connection. Ignoring protocol overhead, approximately how long does the transfer take in theory?

- **A.** About 28 days
- **B.** About 2.2 days
- **C.** About 22 hours
- **D.** About 9.3 days

<details><summary>Answer and explanations</summary>

**Correct: D.** 100 TB × 8 = 800 terabits. 800 × 10¹² bits ÷ 10⁹ bits/s = 800,000 seconds, about 222 hours or 9.3 days.

- **A:** About three times too long. A busy shared link could take this long in practice, but that is not the theoretical time.
- **B:** About four times too short, the usual result of mixing bits and bytes.
- **C:** About ten times too short, the usual result of a dropped power of ten.

**Objective:** SAA Task 3.5 — size transfers to meet workload requirements.
</details>

### Q11. Plan migration waves

A company has dozens of interdependent on-premises servers and must group them into applications, based on observed network connections and utilization, before choosing migration waves. Which service should it use first?

- **A.** AWS Migration Evaluator
- **B.** AWS Application Migration Service
- **C.** AWS Application Discovery Service
- **D.** AWS Config with an aggregator

<details><summary>Answer and explanations</summary>

**Correct: C.** Discovery Service collects configuration, utilization and network-dependency data, which is what you need to group servers into applications. (In real life, AWS Transform now provides discovery and wave planning.)

- **A:** Migration Evaluator builds a cost business case; it does not produce dependency maps for wave planning.
- **B:** Application Migration Service performs the migration; it does not map dependencies.
- **D:** Config records configuration of AWS resources, not on-premises servers.

**Objective:** SAA migration planning — assess workloads and dependencies.
</details>

### Q12. DataSync task slows down

A scheduled DataSync task that used to finish in two hours now takes six, and the CloudWatch metrics show lower throughput. Nothing in the task configuration has changed. What should the operator do first?

- **A.** Disable data verification to shorten each run
- **B.** Compare the task execution details and metrics with the source storage's read performance and the network path's utilization
- **C.** Recreate the task and its locations from scratch to clear any corrupted task state
- **D.** Increase the task's bandwidth limit setting

<details><summary>Answer and explanations</summary>

**Correct: B.** A slowdown with an unchanged configuration usually means a bottleneck outside the task: a busy source file server, a saturated link, or a much larger set of changed files. Find the bottleneck before changing anything.

- **A:** This hides a signal and gives up integrity checking without addressing the cause.
- **C:** Recreating the task discards its history and fixes nothing outside the task.
- **D:** If no bandwidth limit was set, raising it changes nothing; if one was set, nothing about it changed.

**Objective:** SOA Skill 1.3.3 — monitor and troubleshoot data transfer performance.
</details>

---

## 9. Objective and resource crosswalk

| Exam objective | Primary sections |
|---|---|
| SAA 3.5 — ingestion, transfer, transformation, streaming | §§3–6 |
| SAA 4.1 — storage lifecycle and transfer-cost choices | §§3–4, 7 |
| SAA 4.3 — database migration and engine changes | §5 |
| SAA 1.3 / 2.2 — data security, replication, and recovery | §§5, 7 |
| SOA 1.3.3–1.3.4 — S3/data-transfer performance and shared-storage selection | §§3–4, 7 |

### Official references

- [SOA-C03 exam guide](https://docs.aws.amazon.com/aws-certification/latest/sysops-administrator-associate-03/sysops-administrator-associate-03.html)
- [SAA-C03 exam guide](https://docs.aws.amazon.com/aws-certification/latest/solutions-architect-associate-03/solutions-architect-associate-03.html)
- [AWS DataSync](https://docs.aws.amazon.com/datasync/latest/userguide/what-is-datasync.html)
- [AWS Database Migration Service](https://docs.aws.amazon.com/dms/latest/userguide/Welcome.html)
- [AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/what-is-glue.html)
- [AWS Transfer Family](https://docs.aws.amazon.com/transfer/latest/userguide/what-is-aws-transfer-family.html)
- [AWS Storage Gateway](https://docs.aws.amazon.com/filegateway/latest/files3/what-is-file-s3.html)
- [AWS Transform MGN (formerly Application Migration Service)](https://docs.aws.amazon.com/mgn/latest/ug/what-is-mgn.html)
- [AWS Snowball Edge availability change](https://docs.aws.amazon.com/snowball/latest/developer-guide/snowball-edge-availability-change.html)
- [AWS Migration Hub availability change](https://docs.aws.amazon.com/migrationhub/latest/ug/migrationhub-availability-change.html)
- [DMS Fleet Advisor end of support](https://docs.aws.amazon.com/dms/latest/userguide/dms_fleet.advisor-end-of-support.html)
- [AWS Data Transfer Terminal](https://aws.amazon.com/data-transfer-terminal/)
