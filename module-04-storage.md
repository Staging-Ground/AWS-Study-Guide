# Module 4 — Storage

**Covers:** `[BOTH]` · **CloudOps emphasis:** performance monitoring and storage optimization · **Est. time:** 5–6 hrs
**Diagrams:**
- [Storage Selection Decision Tree](https://lucid.app/lucidchart/f2c5334e-e98e-4e54-92ec-f9fef3186754/edit)
- [S3 Storage Classes & Lifecycle](https://lucid.app/lucidchart/35438e31-c9bb-4a06-b69a-526070660a1a/edit)

---

## 1. The four-way fork

Nearly every storage question resolves to one of four shapes. Identify the shape first, then pick the service.

| Shape | Meaning | Service |
|---|---|---|
| **Object** | Data accessed by key over an API. No file system, no hierarchy (prefixes only) | **S3** |
| **Block** | A raw disk attached to one instance, formatted by the OS | **EBS** or **instance store** |
| **File** | A shared file system many clients mount at once | **EFS** or **FSx** |
| **Hybrid** | On-premises systems needing cloud-backed storage | **Storage Gateway** |

### The scope rule — decides more questions than any feature

- **Instance store** — tied to the physical host. Lost on stop or terminate.
- **EBS** — lives in **one AZ**. Cannot be attached across AZs.
- **EFS** — **regional**, mountable from every AZ simultaneously.
- **S3** — **regional**, accessed over HTTPS from anywhere.

**"Shared across Availability Zones" eliminates EBS on sight.** This is the single highest-yield fact in the module.

---

## 2. EBS

### Volume types

| Type | Media | Characteristic | Use for |
|---|---|---|---|
| **gp3** | SSD | **IOPS and throughput set independently of size** | The default. Boot volumes, most workloads |
| **gp2** | SSD | Legacy — IOPS tied to volume size (3 IOPS/GB) | Older deployments |
| **io1 / io2 Block Express** | SSD | Highest IOPS, supports **Multi-Attach** | Mission-critical databases, sub-ms latency |
| **st1** | HDD | Throughput-optimized, sequential | Big data, log processing, data warehouses |
| **sc1** | HDD | Cold, cheapest | Infrequently accessed, cost-driven |

**gp3 vs. gp2** is a favorite cost question. With gp2 you had to over-provision *size* to get IOPS. gp3 decouples them, so "we need more IOPS but not more space" → **gp3**.

**HDD types cannot be boot volumes.** If an answer proposes st1 or sc1 for a root volume, it's wrong on that alone.

### Key behaviors

- **Snapshots are incremental** — only changed blocks are stored, though a restore always gives you a complete volume. Stored in S3 behind the scenes; you don't see the bucket.
- **Copy a snapshot to another Region** for DR. Snapshots themselves are AZ-independent.
- **Restores are lazy-loaded** — first reads are slow until blocks are pulled. **Fast Snapshot Restore** eliminates that at a cost.
- **Volumes can be resized live** (increase only), and the type can be changed without downtime.
- **Encryption** uses KMS. Snapshots of encrypted volumes are encrypted, and volumes restored from them are too. To encrypt an existing unencrypted volume: snapshot it, copy the snapshot *with* encryption enabled, restore from that copy.
- **An AMI is a snapshot plus launch metadata.**

### Multi-Attach — a trap, not a solution

io1/io2 can attach to up to **16 instances**, but only **within the same AZ**, and only with a cluster-aware file system that handles concurrent writes. It is not general shared storage. **If a scenario says "shared file access," the answer is EFS**, not Multi-Attach.

### Operational performance checks

For CloudOps scenarios, use CloudWatch EBS metrics such as `VolumeQueueLength`, read/write operations and bytes, and `BurstBalance` (for burstable volume types) to distinguish a saturated volume from an undersized instance or application bottleneck. Compare observed IOPS and throughput with the volume's provisioned limits; then tune gp3 IOPS/throughput or choose a more suitable volume type. A depleted burst balance can explain performance loss on burst-based volumes.

---

## 3. EFS and FSx

### EFS

- Fully managed **NFS** for Linux. Regional, multi-AZ by design, grows and shrinks automatically.
- **Performance modes:** General Purpose (default, lowest latency) vs. Max I/O (higher throughput, higher latency, thousands of clients).
- **Throughput modes:** Bursting (scales with size), Provisioned (set it explicitly), Elastic (scales automatically — the modern default).
- **Storage classes:** Standard and One Zone, each with an **Infrequent Access** tier. Lifecycle policies move files to IA after a set period of no access.
- Encryption at rest and in transit; access controlled by security groups and POSIX permissions.

### FSx — four variants, each with a signature

| Variant | Signature phrase |
|---|---|
| **FSx for Windows File Server** | **SMB, NTFS, Active Directory integration**, Windows applications |
| **FSx for Lustre** | **HPC, machine learning, hundreds of GB/s**, can link directly to an S3 bucket |
| **FSx for NetApp ONTAP** | **Multi-protocol** (NFS + SMB + iSCSI), snapshots, dedup, existing NetApp environments |
| **FSx for OpenZFS** | Migrating **ZFS** workloads, low-latency NFS |

**"Windows" plus "shared file system" → FSx for Windows, never EFS.** EFS is NFS-only and doesn't speak SMB. This pair is deliberately tested.

**FSx for Lustre + S3 linkage** is worth knowing: it can present an S3 bucket as a high-performance file system and write results back. "Run HPC processing over data in S3" → Lustre.

### FSx backups and versioning `[CloudOps]`

SOA-C03 Skill 2.3.3 names versioning for "storage services (for example, Amazon S3, Amazon FSx)". The mechanisms differ by service:

| Service | Point-in-time protection | Who restores, and how |
|---|---|---|
| **FSx for Windows File Server** | **Shadow copies** (Windows Previous Versions) on a schedule you set | **Users restore their own files** from the Previous Versions tab |
| **FSx for NetApp ONTAP / OpenZFS** | **Snapshots** on volumes, visible in a `.snapshot` directory | Users or admins copy files back from the snapshot |
| **All FSx types** | Automatic daily backups plus user-initiated backups (FSx for Lustre: persistent file systems only, not scratch); integrated with **AWS Backup** | An admin restores **the whole file system to a new file system** |
| **EFS** | No native versioning; use **AWS Backup** | Item-level restore of files or directories from a recovery point |
| **S3** | **Versioning** | Restore an earlier version, or remove the delete marker |

**The discriminator:** "users must recover previous versions of individual files themselves" means shadow copies (Windows) or snapshots (ONTAP/OpenZFS). Backups are for recovering a whole file system, and they always restore to a new file system.

**Amazon S3 Files** provides a shared file-system interface to data in an S3 bucket or prefix, with file and directory operations and synchronization between the file system and S3. Consider it when a file-based application needs to work directly with data that belongs in S3. Compare its access and synchronization characteristics with EFS and FSx; it is not a blanket replacement for a native shared file system. See [Working with Amazon S3 Files](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-files.html).

---

## 4. S3

### Fundamentals

- **Buckets** hold **objects** keyed by name. Bucket names are **globally unique**; data is **regional**.
- Objects up to **5 TB**. **Multipart upload** is required over 5 GB and recommended over 100 MB.
- **11 nines of durability** (99.999999999%) — durability is about not losing data, availability is about being able to reach it. Classes differ in availability, not durability.
- **Strong read-after-write consistency** for all operations. (Older material describes eventual consistency; that changed in 2020 and is now a stale distractor.)
- **Versioning** keeps every version, protects against accidental deletion and overwrite. A delete creates a **delete marker**. **MFA Delete** adds a second factor for permanent deletion.

### Storage classes

See the [classes and lifecycle diagram](https://lucid.app/lucidchart/35438e31-c9bb-4a06-b69a-526070660a1a/edit) for the full grid. The essentials:

| Class | Retrieval | Min duration | Retrieval fee | Use for |
|---|---|---|---|---|
| **Standard** | ms | none | none | Active data |
| **Intelligent-Tiering** | ms | none | **none** | **Unknown/changing access patterns** |
| **Standard-IA** | ms | 30 days | yes | Infrequent, instant when needed |
| **One Zone-IA** | ms | 30 days | yes | **Recreatable** data only |
| **Glacier Instant Retrieval** | ms | 90 days | yes | Archives needing instant access |
| **Glacier Flexible Retrieval** | 1 min – 12 hrs | 90 days | yes | Archives with an hours-long SLA |
| **Glacier Deep Archive** | 12 – 48 hrs | 180 days | yes | 7-year compliance retention |

**The method:** read for the **retrieval SLA** first, then choose the cheapest class that clears it. Both "too slow" and "too fast" are wrong — paying Standard-IA prices for cold archives is as wrong as putting a 12-hour-SLA archive in Deep Archive.

**Two phrases that decide instantly:**
- "**access patterns are unknown or changing**" → **Intelligent-Tiering** (no retrieval fees is why)
- "**data can be regenerated / secondary copies / thumbnails**" → **One Zone-IA**

### Lifecycle policies

Move objects by age, prefix, or tag; or expire them entirely. **Transitions only move down the chain** — you can't lifecycle an object back to a warmer class. Rules can also delete **noncurrent versions** and clean up **incomplete multipart uploads**, both commonly missed cost savings. **Since September 2024, new or edited lifecycle configurations skip objects smaller than 128 KB by default**, because transitioning them usually costs more than it saves. §5 explains why.

### Security

- **Block Public Access** is on by default at the account and bucket level, and overrides any policy or ACL that would make objects public.
- **Bucket policies** are resource-based; **ACLs** are legacy and AWS now recommends disabling them.
- **Presigned URLs** grant temporary access to a specific object without changing permissions — the answer for "let a user download a private file for a limited time."
- **Encryption at rest:** SSE-S3 (AWS-managed keys, default), SSE-KMS (your KMS key, auditable, supports key policies), SSE-C (you supply the key on every request), or client-side.
- **Object Lock** provides WORM (write once, read many) in Governance or Compliance mode. **Compliance mode cannot be overridden by anyone, including the root user** — that's the tell for regulatory retention.

### Notable features

- **Replication** — CRR (cross-Region) for DR, latency, compliance; SRR (same-Region) for log aggregation or account separation. **Requires versioning on both buckets.** Not retroactive — existing objects need **S3 Batch Replication**.
- **Transfer Acceleration** — routes uploads through a CloudFront edge onto the AWS backbone. For **long-distance uploads over the internet**, not same-Region traffic.
- **S3 Select** — SQL-like queries retrieving only the needed subset of an object, cutting transfer cost.
- **Event notifications** → SNS, SQS, Lambda, or EventBridge.
- **Requester Pays** — the downloader pays transfer costs. For public dataset distribution.
- **Static website hosting**, usually fronted by CloudFront with OAC.

---

## 5. Storage economics — the cost traps behind the storage classes ⚔️

Storage cost questions are rarely about the per-GB rate, and that is exactly what the exam exploits. The prices below are rounded `us-east-1` list rates for illustration. Rates drift, so check current pricing before using any of this for a real budget. The **structural rules** — the 128 KB minimum, the 30/90/180-day minimum durations, per-object overhead — are fixed properties of the classes and are what gets tested.

### 5.1 Why the gotchas exist

S3 bills on three independent dimensions, and the cheaper classes trade one for another:

1. **Bytes stored** — per GB-month, but some classes bill each object as if it were at least a minimum size
2. **Objects** — per-object overhead and monitoring fees
3. **Operations** — PUTs, GETs, lifecycle transitions, retrievals and restores

Moving data to a cheaper class reduces the first dimension and raises the other two. If your data is many small objects, or is read more often than you assumed, the move loses money.

### 5.2 The 128 KB minimum, worked out

**Standard-IA, One Zone-IA and Glacier Instant Retrieval bill every object as at least 128 KB.** Take 10 million thumbnails at 20 KB each (200 GB of actual data):

| | Billed size | Monthly storage | One-time transition cost |
|---|---|---|---|
| S3 Standard | 200 GB | ~$4.60 | — |
| Standard-IA | ~1,220 GB (10M × 128 KB) | ~$15.26 | ~$100 (10M × $0.01 per 1,000) |

You would pay $100 to move the data, then more than three times as much every month. The lifecycle rule looks like a cost optimization and is a 230% increase.

**What changed in 2024:** new or edited lifecycle rules now skip objects under 128 KB by default. You can still walk into this trap by uploading directly with `x-amz-storage-class: STANDARD_IA`, by overriding the default (an `ObjectSizeGreaterThan` filter or the `varies_by_storage_class` setting), or with lifecycle configurations created before September 2024 that were never edited. On the exam, the trap is the scenario itself: "millions of small objects, move to IA to save money."

### 5.3 Archiving tiny objects is worse

Glacier Flexible Retrieval and Deep Archive have no 128 KB minimum, but they add **about 40 KB of overhead per object**: 32 KB for the archive index billed at the Glacier rate, plus 8 KB of metadata billed at the **S3 Standard** rate.

The same 10 million 20 KB objects in Deep Archive:

- Glacier-rate storage: 10M × 52 KB ≈ 496 GB × $0.00099 ≈ **$0.49**
- Standard-rate metadata: 10M × 8 KB ≈ 76 GB × $0.023 ≈ **$1.75**
- Total ≈ **$2.24 a month** versus $4.60 in Standard, a saving of about $2.36
- Transition cost: 10M × $0.05 per 1,000 ≈ **$500**, so payback takes about **18 years**

The 8 KB of metadata at Standard rates costs more than all the Glacier storage combined.

**The fix is aggregation, not tiering.** Tar, zip or repack small files into larger archives before they go cold. For logs and analytics data, compact into Parquet with files in the hundreds of megabytes. A single 200 MB archive costs a fraction of 10,000 objects of 20 KB in any class.

### 5.4 Retrieval fees and the break-even point

| Class | Storage $/GB-month | Retrieval $/GB | Break-even vs. the class above |
|---|---|---|---|
| Standard | ~0.023 | free | — |
| Standard-IA | ~0.0125 | ~0.01 | Loses if you read the data more than about once a month |
| Glacier Instant Retrieval | ~0.004 | ~0.03 | Beats Standard-IA if you read less than about 40% of it per month |
| Glacier Flexible Retrieval | ~0.0036 | bulk free; standard ~0.01; expedited ~0.03 | Retrieval takes minutes to hours |
| Deep Archive | ~0.00099 | bulk ~0.0025; standard ~0.02 | Retrieval takes 12–48 hours |

Do the arithmetic on Standard-IA: storage plus one full read a month is $0.0125 + $0.01 = $0.0225, essentially the same as Standard's $0.023. Read it twice a month and IA costs more. IA GET requests also cost about 2.5 times as much as Standard GETs.

**The retrieval bill that actually hurts:** restoring 50 TB from Deep Archive at standard speed is roughly $1,000 in retrieval charges, plus request fees, plus Standard-rate storage for the temporary restored copies for as long as they exist. **Price the restore before you design the archive.**

### 5.5 The silent costs

Three things bill indefinitely without showing up where you would look:

- **Incomplete multipart uploads.** A failed 5 GB upload leaves parts in the bucket that never appear in a normal object listing and never expire on their own. Set `AbortIncompleteMultipartUpload` (for example, 7 days) on every bucket. Most accounts have some of this waste.
- **Noncurrent versions.** With versioning on, overwriting a 10 GB file every night stores another 300 GB of history each month. Lifecycle rules must target **`NoncurrentVersionExpiration`** separately from current objects.
- **Delete markers.** Deleting an object in a versioned bucket adds a marker and frees no space. Once the noncurrent versions behind a marker expire, the orphaned marker remains; enable **expired object delete marker** cleanup in the lifecycle rule.

The symptom to recognize: **"storage keeps growing even though the application deletes objects"** means versioning without noncurrent-version expiration, or abandoned multipart uploads.

### 5.6 Intelligent-Tiering isn't free either

Intelligent-Tiering charges a monitoring and automation fee of about **$0.0025 per 1,000 objects per month** (about $2.50 per million) for objects of **128 KB or larger**. Objects smaller than 128 KB are not monitored and not charged the fee, but they are **never moved out of the Frequent Access tier**, so they get no savings.

Where it hurts: very large numbers of objects just over 128 KB. 100 million objects of 200 KB (about 19 TB) cost about $250 a month in monitoring. If they all moved to the Infrequent Access tier, the saving would be about $200 a month, so the fee consumes all of it. Intelligent-Tiering is the right default for unpredictable access on reasonably large objects, and a poor choice for huge counts of small ones.

### 5.7 Best practice per class

| Class | Use for | Don't use for |
|---|---|---|
| **Standard** | Active data; anything read weekly or more; **small objects regardless of temperature** | Genuinely cold bulk data |
| **Intelligent-Tiering** | Unknown or shifting access patterns; objects well over 128 KB; mixed-temperature buckets | Huge counts of small objects; data with a known, stable pattern |
| **Standard-IA** | Backups, older documents, data read a few times a year but needed instantly | Anything read more than monthly; objects under ~128 KB; data deleted within 30 days |
| **One Zone-IA** | Reproducible data only: thumbnails, transcodes, secondary copies, cross-Region replicas | Your only copy of anything |
| **Glacier Instant Retrieval** | Medical images, media archives and compliance data needing millisecond access a few times a year | Data retrieved in bulk regularly (the $0.03/GB adds up) |
| **Glacier Flexible Retrieval** | Archives with an hours-long SLA; bulk retrieval is free | Anything with a tight RTO |
| **Deep Archive** | 7–10-year retention, tape replacement, "we'll probably never read this" | Any SLA under ~12 hours; small objects |

### 5.8 Before you write a lifecycle rule

1. **Measure first.** S3 Storage Lens gives a free dashboard of object counts, sizes and incomplete multipart upload bytes. Storage Class Analysis watches actual access patterns and suggests transition ages.
2. **Check the object-size distribution, not just total bytes.** Average object size is the single number that decides whether tiering helps.
3. **Filter rules by prefix, tag or object size** rather than applying them bucket-wide.
4. **Don't tier data you are about to delete.** You pay the transition fee plus the minimum-duration charge for nothing.
5. **Price the restore, not just the storage.**

### 5.9 The same trap elsewhere

- **EFS:** lifecycle management moves files to EFS Infrequent Access or Archive, but files smaller than 128 KB are always kept in Standard, and reads from the cold classes carry per-GB access charges.
- **EBS snapshots:** the snapshot archive tier is cheaper to store but has a 90-day minimum and a per-GB restore fee. It suits snapshots kept for compliance, not ones you may restore next week.
- **Replication:** Cross-Region Replication doubles storage and adds inter-Region transfer. Replicating noncurrent versions multiplies both.

### 5.10 How the exam frames it

SAA questions won't ask you to compute any of this. They test whether you know which lever a given detail pulls:

| Scenario detail | Implication |
|---|---|
| "Millions of small objects" | The 128 KB minimum makes IA and Glacier IR wrong; aggregate or keep in Standard |
| "Accessed a few times per day" | IA is wrong; Standard is right |
| "Can be regenerated" | One Zone-IA |
| "Unknown or changing access patterns" | Intelligent-Tiering |
| "Deleted after two weeks" | The 30-day minimum makes IA wrong |
| "Must be retrievable within 12 hours" (a hard limit) | Glacier Flexible Retrieval (standard 3–5 hours). Deep Archive's standard retrieval takes *up to* 12 hours, which leaves no margin |
| "Retrieval within 24–48 hours is acceptable" | Deep Archive |
| "Storage grows despite deletions" | Noncurrent versions, delete markers or incomplete multipart uploads |

---

## 6. Storage Gateway

Hybrid bridge between on-premises systems and AWS storage.

| Type | Presents | Backs onto | Use for |
|---|---|---|---|
| **S3 File Gateway** | NFS / SMB | S3 objects | On-prem apps writing files that should land in S3 |
| **FSx File Gateway** | SMB | FSx for Windows | Low-latency on-prem access to Windows file shares |
| **Volume Gateway — Cached** | iSCSI block | S3, with **hot data cached locally** | Primary data in AWS, local cache for speed |
| **Volume Gateway — Stored** | iSCSI block | **All data local**, async backup to S3 | Primary data on-prem, cloud as backup |
| **Tape Gateway** | Virtual tape library | S3 / Glacier | **Replacing physical tape backup** while keeping existing backup software |

**Cached vs. Stored** is the discriminator: *where does the primary copy live?* Cached = in AWS. Stored = on-premises. "Existing tape backup infrastructure" → **Tape Gateway**, always.

**Storage Gateway vs. DataSync** (Module 11 preview): DataSync is for **one-time or scheduled bulk transfer**; Storage Gateway is for **ongoing hybrid access**.

---

## 7. Discriminators — quick recall

| If the scenario says… | The answer is… |
|---|---|
| Shared file access across AZs | **EFS** |
| File-based application needs file semantics over data kept in S3 | **S3 Files** |
| Windows / SMB / Active Directory shared files | **FSx for Windows** |
| HPC or ML with data in S3 | **FSx for Lustre** |
| Highest possible IOPS, temporary data OK | **Instance store** |
| Mission-critical database, sub-ms, highest IOPS | **io2 Block Express** |
| More IOPS without more capacity | **gp3** |
| Big sequential reads, log processing | **st1** |
| Unknown or changing access patterns | **S3 Intelligent-Tiering** |
| Data can be recreated, cut cost | **One Zone-IA** |
| Archive retrievable within hours | **Glacier Flexible Retrieval** |
| 7-year regulatory retention, cheapest | **Glacier Deep Archive** |
| Regulatory WORM nobody can override | **Object Lock, Compliance mode** |
| Temporary download link for a private object | **Presigned URL** |
| Speed up global uploads to a bucket | **Transfer Acceleration** |
| Query a subset of a large object | **S3 Select** |
| Replace physical tape backup | **Tape Gateway** |
| On-prem app writes files that must land in S3 | **S3 File Gateway** |
| Encrypt an existing unencrypted EBS volume | Snapshot → **copy with encryption** → restore |
| Users restore earlier versions of their own files on FSx for Windows | **Shadow copies** |
| Millions of small objects, "move to IA to save money" | **Keep in Standard or aggregate**: the 128 KB minimum makes IA cost more |
| Storage grows even though objects are deleted | **Noncurrent-version expiration** and **abort incomplete multipart uploads** lifecycle rules |
| Cut S3 cost without knowing access patterns, large objects | **Intelligent-Tiering** (objects under 128 KB never leave the frequent tier) |

---

## 8. Scenario drills

---

**Q1.** A web application runs on EC2 instances in three Availability Zones. All instances must read and write the same set of uploaded documents concurrently. Which storage should be used?

- **A.** Amazon EFS mounted from all instances
- **B.** Separate EBS volumes with an hourly snapshot copy
- **C.** Instance store volumes with a synchronization script
- **D.** An EBS io2 volume with Multi-Attach enabled

<details><summary>Answer</summary>

**A.** EFS is a regional, multi-AZ shared file system supporting concurrent read/write from many clients.

- **B** — separate volumes with hourly copies means four different versions of the truth. Not concurrent access.
- **C** — instance store is ephemeral and host-bound; a sync script produces eventual divergence, not shared state.
- **D** — Multi-Attach works only **within a single AZ**, caps at 16 instances, and requires a cluster-aware file system. It fails the three-AZ requirement outright.

**Pattern:** "concurrent" plus "across AZs" is EFS. Multi-Attach is placed here specifically to catch people who know it exists but not its constraints.
</details>

---

**Q2.** A company stores 200 TB of compliance records that must be retained for seven years. Retrieval is expected roughly once a year and a 24-hour retrieval window is acceptable. Which storage class minimizes cost?

- **A.** S3 Glacier Flexible Retrieval
- **B.** S3 Glacier Deep Archive
- **C.** S3 Glacier Instant Retrieval
- **D.** S3 Standard-IA

<details><summary>Answer</summary>

**B.** Deep Archive is the cheapest class available, standard retrieval completes within 12 hours — comfortably inside a 24-hour window — and the 180-day minimum duration is irrelevant against a seven-year retention.

- **A** — Flexible Retrieval would satisfy the SLA but costs more per GB than Deep Archive, and the question asks for minimum cost.
- **C** — Glacier Instant Retrieval buys millisecond access the requirement doesn't ask for, at higher storage cost.
- **D** — Standard-IA is priced for millisecond access. Paying that for data read once a year wastes enormous money at 200 TB.

**Pattern:** with a generous retrieval window, always fall to the cheapest class that clears it. Compare against the previous module's 12-hour question — the same setup, a different SLA, a different answer.
</details>

---

**Q3.** An application generates thumbnail images from originals stored in S3 Standard. The thumbnails are accessed infrequently and can be regenerated at any time. What is the most cost-effective storage class for the thumbnails?

- **A.** S3 Standard-IA
- **B.** S3 Glacier Flexible Retrieval
- **C.** S3 One Zone-IA
- **D.** S3 Standard

<details><summary>Answer</summary>

**C.** One Zone-IA is roughly 20% cheaper than Standard-IA. Its weakness is that data is lost if the AZ is lost — which doesn't matter here, because the thumbnails are derived and can be regenerated.

- **A** — Standard-IA replicates across three AZs, and you'd be paying for durability the workload doesn't need.
- **B** — Glacier's retrieval delay is unacceptable for images an application serves on demand.
- **D** — Standard is the most expensive and the data is infrequently accessed.

**Pattern:** "can be regenerated / derived / secondary copy" is the One Zone-IA signature. Without that phrase, One Zone-IA is usually the wrong answer.
</details>

---

**Q4.** A financial institution must store transaction records so that they cannot be deleted or modified by anyone — including administrators and the account root user — for five years. What should be implemented?

- **A.** A bucket policy denying `s3:DeleteObject`
- **B.** S3 Object Lock in Governance mode
- **C.** S3 Versioning with MFA Delete
- **D.** S3 Object Lock in Compliance mode

<details><summary>Answer</summary>

**D.** Compliance mode makes objects immutable for the retention period with **no override path for anyone**, root included. That's precisely the stated requirement.

- **A** — a bucket policy can be edited by anyone with permission to edit it. Not immutability.
- **B** — Governance mode explicitly allows users with the `s3:BypassGovernanceRetention` permission to override. The question rules that out.
- **C** — MFA Delete raises the bar but a root user with MFA can still delete. It's a control, not immutability.

**Pattern:** "nobody, including root, can delete it" has exactly one answer. Governance vs. Compliance turns entirely on whether an override exists.
</details>

---

**Q5.** A Windows-based application requires a shared file system supporting SMB and integration with the company's Active Directory. What should be used?

- **A.** Amazon S3 with File Gateway
- **B.** Amazon EFS
- **C.** Amazon FSx for Windows File Server
- **D.** EBS Multi-Attach

<details><summary>Answer</summary>

**C.** FSx for Windows File Server provides native SMB, NTFS semantics, and Active Directory integration.

- **A** — File Gateway is for bridging *on-premises* systems to S3; nothing here is on-premises, and the underlying store is object, not a native Windows file system.
- **B** — EFS is NFS-only. It does not speak SMB, which is a hard disqualifier regardless of anything else.
- **D** — Multi-Attach is single-AZ block storage requiring a cluster-aware file system. It isn't a shared file service.

**Pattern:** "SMB," "Windows," or "Active Directory" plus shared files → FSx for Windows. EFS is placed as the distractor every time.
</details>

---

**Q6.** A database on EC2 requires 60,000 IOPS with consistent sub-millisecond latency, and the data must survive an instance restart. Which volume should be attached?

- **A.** st1
- **B.** io2 Block Express
- **C.** An instance store volume
- **D.** gp3

<details><summary>Answer</summary>

**B.** io2 Block Express is built for the highest IOPS with consistent sub-millisecond latency, and EBS persists across restarts.

- **A** — st1 is a throughput-optimized HDD for sequential workloads; random database IOPS is its worst case, and it can't be a boot volume.
- **C** — instance store offers extremely high IOPS but is **ephemeral**. The persistence requirement rules it out.
- **D** — gp3 tops out well below 60,000 IOPS per volume and doesn't guarantee sub-millisecond consistency.

**Pattern:** two requirements — extreme IOPS *and* persistence. Instance store satisfies one, gp3 the other, io2 both.
</details>

---

**Q7.** A company is decommissioning its physical tape library but wants to keep its existing backup software and workflows, writing backups to AWS instead. What should be deployed?

- **A.** S3 File Gateway
- **B.** Volume Gateway in stored mode
- **C.** AWS DataSync
- **D.** Tape Gateway

<details><summary>Answer</summary>

**D.** Tape Gateway presents a virtual tape library over iSCSI, so existing backup software sees tapes and keeps working while data lands in S3 and Glacier.

- **A** — File Gateway presents NFS/SMB file shares, again requiring the backup workflow to change.
- **B** — Volume Gateway presents block volumes, not tapes. The backup software would need reconfiguration.
- **C** — DataSync is a bulk transfer service; it doesn't emulate tape and wouldn't integrate with backup software.

**Pattern:** "existing backup software" plus "tape" is Tape Gateway's exact purpose. The phrase "keep existing workflows" is the signal.
</details>

---

**Q8.** An unencrypted EBS volume attached to a production instance must be encrypted with minimal data loss. What is the correct procedure?

- **A.** Take a snapshot, copy the snapshot with encryption enabled, create a volume from the encrypted copy, and attach it
- **B.** Enable encryption on the existing volume in the console
- **C.** Enable default encryption for the account, which retroactively encrypts existing volumes
- **D.** Create a new encrypted volume and use `rsync` to move the data

<details><summary>Answer</summary>

**A.** Encryption can't be toggled on an existing volume. The supported path is snapshot → **encrypted copy** of the snapshot → new volume from that copy.

- **B** — there is no such option. EBS encryption is set at creation.
- **C** — account-level default encryption applies to **newly created** volumes only. It is never retroactive.
- **D** — technically it would move the data, but it's manual, error-prone, and requires downtime the question wants minimized. The exam prefers the native path.

**Pattern:** "encrypt something that already exists" almost always means snapshot, copy with encryption, restore. The same shape applies to RDS.
</details>

---

**Q9.** EC2 instances and Lambda functions in a VPC run a file-based application. It needs full read/write file system semantics (including editing and renaming existing files) over data that must stay in an S3 bucket, with changes synchronized back to the bucket. Which service is designed for this?

- **A.** Amazon EFS, with a scheduled DataSync task copying between EFS and the bucket
- **B.** An S3 File Gateway appliance deployed on EC2
- **C.** Amazon S3 Files
- **D.** Mountpoint for Amazon S3 on each instance and function

<details><summary>Answer</summary>

**C.** S3 Files is a shared NFS file system linked to a bucket or prefix. It provides full file system semantics, mounts on EC2, Lambda, ECS and EKS, and synchronizes changes in both directions.

- **A** — The data would live in EFS, and the scheduled copy leaves the two out of sync between runs.
- **B** — File Gateway exists to give on-premises applications access to S3. Running it on EC2 adds an appliance to manage, and Lambda cannot mount it.
- **D** — Mountpoint gives high-throughput file access to S3 but does not support modifying or renaming existing files, and it does not run inside Lambda.

**Objective:** Evaluate shared storage solutions and select file and object storage based on workload requirements.
</details>

---

**Q10.** A company stores 10 million product thumbnails, averaging 20 KB, in S3 Standard. To cut costs, an engineer uploads all new thumbnails directly with the `STANDARD_IA` storage class and copies the existing ones into Standard-IA. The next month's S3 bill is higher. What is the most likely reason?

- **A.** Standard-IA has lower durability, so AWS adds a replication surcharge
- **B.** S3 moves Standard-IA objects back to Standard whenever they are read, and charges a transition fee each time
- **C.** Standard-IA charges a monitoring fee per object
- **D.** Standard-IA bills each object as at least 128 KB, and the copy requests added per-request charges

<details><summary>Answer</summary>

**D.** At 20 KB, each object is billed as 128 KB in Standard-IA, more than six times its size, and every copy is a billable request. The per-GB rate is lower, but the billed GB are far higher.

- **A** — Standard-IA has the same 11-nines durability as Standard and no replication surcharge.
- **B** — Objects never move back on their own; that automatic movement is Intelligent-Tiering behavior, and it carries no fee.
- **C** — The monitoring fee belongs to Intelligent-Tiering, not Standard-IA.

**Pattern:** "many small objects" plus "move to IA" is a cost increase. Keep small objects in Standard or aggregate them into larger objects.
</details>

---

**Q11.** Versioning is enabled on a bucket that stores nightly 10 GB exports. The export job overwrites the same key every night and deletes exports older than 7 days. The bucket's size keeps growing every month. Which TWO lifecycle actions address this? (Select TWO)

- **A.** Suspend versioning and leave existing versions in place
- **B.** Expire noncurrent versions after a set number of days
- **C.** Transition current versions to Standard-IA after 30 days
- **D.** Enable S3 Transfer Acceleration
- **E.** Abort incomplete multipart uploads after 7 days

<details><summary>Answer</summary>

**B and E.** Every overwrite and delete leaves a noncurrent version that is kept forever without a `NoncurrentVersionExpiration` rule. Large exports use multipart upload, and failed uploads leave invisible parts that bill until they are aborted.

- **A** — Suspending versioning stops new versions from accumulating but keeps all existing ones, so the bucket stays large.
- **C** — This changes the price per GB of current data but does nothing about noncurrent versions and abandoned parts piling up. With a 7-day life, the 30-day IA minimum would also add charges.
- **D** — Transfer Acceleration changes upload paths, not storage.

**Pattern:** "storage grows despite deletions" → noncurrent versions, delete markers or incomplete multipart uploads.
</details>

---

## 9. Before you move on — self-check

- [ ] Which storage services are AZ-scoped, and which are regional?
- [ ] Why is EBS Multi-Attach not the answer to "shared file access"?
- [ ] gp3 vs. gp2 — what changed, and which cost question does it solve?
- [ ] Which EBS types can't be boot volumes?
- [ ] EFS vs. FSx for Windows — the one-word disqualifier
- [ ] When does S3 Files fit better than a native EFS or FSx file share?
- [ ] Name the four FSx variants and each signature phrase
- [ ] Minimum storage durations for the IA and Glacier classes
- [ ] What makes One Zone-IA safe to use, and when is it reckless?
- [ ] Object Lock Governance vs. Compliance mode
- [ ] Two prerequisites for S3 replication
- [ ] Volume Gateway cached vs. stored — what's the deciding question?
- [ ] How do you encrypt an existing unencrypted volume?
- [ ] FSx for Windows shadow copies vs. FSx backups — which lets users restore their own files?
- [ ] Why can moving 10 million 20 KB objects to Standard-IA *raise* the bill? What changed in lifecycle defaults in 2024?
- [ ] Why does Deep Archive's per-object overhead make it a poor home for tiny files, and what is the fix?
- [ ] At what read frequency does Standard-IA stop saving money over Standard?
- [ ] Name the three "silent" S3 costs and the lifecycle setting that fixes each
- [ ] Which objects does Intelligent-Tiering never move or monitor?

---

**Next:** Module 5 — Databases & Caching (RDS, Aurora, DynamoDB, ElastiCache, and the analytics fork).
