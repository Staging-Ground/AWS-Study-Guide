# Module 4 — Storage

**Covers:** `[BOTH]` · **Est. time:** 5–6 hrs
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

Move objects by age, prefix, or tag; or expire them entirely. **Transitions only move down the chain** — you can't lifecycle an object back to a warmer class. Rules can also delete **noncurrent versions** and clean up **incomplete multipart uploads**, both commonly missed cost savings.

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

## 5. Storage Gateway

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

## 6. Discriminators — quick recall

| If the scenario says… | The answer is… |
|---|---|
| Shared file access across AZs | **EFS** |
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

---

## 7. Scenario drills

---

**Q1.** A web application runs on EC2 instances in three Availability Zones. All instances must read and write the same set of uploaded documents concurrently. Which storage should be used?

- **A.** An EBS io2 volume with Multi-Attach enabled
- **B.** Amazon EFS mounted from all instances
- **C.** Instance store volumes with a synchronization script
- **D.** Separate EBS volumes with an hourly snapshot copy

<details><summary>Answer</summary>

**B.** EFS is a regional, multi-AZ shared file system supporting concurrent read/write from many clients.

- **A** — Multi-Attach works only **within a single AZ**, caps at 16 instances, and requires a cluster-aware file system. It fails the three-AZ requirement outright.
- **C** — instance store is ephemeral and host-bound; a sync script produces eventual divergence, not shared state.
- **D** — separate volumes with hourly copies means four different versions of the truth. Not concurrent access.

**Pattern:** "concurrent" plus "across AZs" is EFS. Multi-Attach is placed here specifically to catch people who know it exists but not its constraints.
</details>

---

**Q2.** A company stores 200 TB of compliance records that must be retained for seven years. Retrieval is expected roughly once a year and a 24-hour retrieval window is acceptable. Which storage class minimizes cost?

- **A.** S3 Standard-IA
- **B.** S3 Glacier Instant Retrieval
- **C.** S3 Glacier Flexible Retrieval
- **D.** S3 Glacier Deep Archive

<details><summary>Answer</summary>

**D.** Deep Archive is the cheapest class available, standard retrieval completes within 12 hours — comfortably inside a 24-hour window — and the 180-day minimum duration is irrelevant against a seven-year retention.

- **A** — Standard-IA is priced for millisecond access. Paying that for data read once a year wastes enormous money at 200 TB.
- **B** — Glacier Instant Retrieval buys millisecond access the requirement doesn't ask for, at higher storage cost.
- **C** — Flexible Retrieval would satisfy the SLA but costs more per GB than Deep Archive, and the question asks for minimum cost.

**Pattern:** with a generous retrieval window, always fall to the cheapest class that clears it. Compare against the previous module's 12-hour question — the same setup, a different SLA, a different answer.
</details>

---

**Q3.** An application generates thumbnail images from originals stored in S3 Standard. The thumbnails are accessed infrequently and can be regenerated at any time. What is the most cost-effective storage class for the thumbnails?

- **A.** S3 Standard
- **B.** S3 Standard-IA
- **C.** S3 One Zone-IA
- **D.** S3 Glacier Flexible Retrieval

<details><summary>Answer</summary>

**C.** One Zone-IA is roughly 20% cheaper than Standard-IA. Its weakness is that data is lost if the AZ is lost — which doesn't matter here, because the thumbnails are derived and can be regenerated.

- **A** — Standard is the most expensive and the data is infrequently accessed.
- **B** — Standard-IA replicates across three AZs, and you'd be paying for durability the workload doesn't need.
- **D** — Glacier's retrieval delay is unacceptable for images an application serves on demand.

**Pattern:** "can be regenerated / derived / secondary copy" is the One Zone-IA signature. Without that phrase, One Zone-IA is usually the wrong answer.
</details>

---

**Q4.** A financial institution must store transaction records so that they cannot be deleted or modified by anyone — including administrators and the account root user — for five years. What should be implemented?

- **A.** S3 Versioning with MFA Delete
- **B.** S3 Object Lock in Governance mode
- **C.** S3 Object Lock in Compliance mode
- **D.** A bucket policy denying `s3:DeleteObject`

<details><summary>Answer</summary>

**C.** Compliance mode makes objects immutable for the retention period with **no override path for anyone**, root included. That's precisely the stated requirement.

- **A** — MFA Delete raises the bar but a root user with MFA can still delete. It's a control, not immutability.
- **B** — Governance mode explicitly allows users with the `s3:BypassGovernanceRetention` permission to override. The question rules that out.
- **D** — a bucket policy can be edited by anyone with permission to edit it. Not immutability.

**Pattern:** "nobody, including root, can delete it" has exactly one answer. Governance vs. Compliance turns entirely on whether an override exists.
</details>

---

**Q5.** A Windows-based application requires a shared file system supporting SMB and integration with the company's Active Directory. What should be used?

- **A.** Amazon EFS
- **B.** Amazon FSx for Windows File Server
- **C.** Amazon S3 with File Gateway
- **D.** EBS Multi-Attach

<details><summary>Answer</summary>

**B.** FSx for Windows File Server provides native SMB, NTFS semantics, and Active Directory integration.

- **A** — EFS is NFS-only. It does not speak SMB, which is a hard disqualifier regardless of anything else.
- **C** — File Gateway is for bridging *on-premises* systems to S3; nothing here is on-premises, and the underlying store is object, not a native Windows file system.
- **D** — Multi-Attach is single-AZ block storage requiring a cluster-aware file system. It isn't a shared file service.

**Pattern:** "SMB," "Windows," or "Active Directory" plus shared files → FSx for Windows. EFS is placed as the distractor every time.
</details>

---

**Q6.** A database on EC2 requires 60,000 IOPS with consistent sub-millisecond latency, and the data must survive an instance restart. Which volume should be attached?

- **A.** gp3
- **B.** io2 Block Express
- **C.** st1
- **D.** An instance store volume

<details><summary>Answer</summary>

**B.** io2 Block Express is built for the highest IOPS with consistent sub-millisecond latency, and EBS persists across restarts.

- **A** — gp3 tops out well below 60,000 IOPS per volume and doesn't guarantee sub-millisecond consistency.
- **C** — st1 is a throughput-optimized HDD for sequential workloads; random database IOPS is its worst case, and it can't be a boot volume.
- **D** — instance store offers extremely high IOPS but is **ephemeral**. The persistence requirement rules it out.

**Pattern:** two requirements — extreme IOPS *and* persistence. Instance store satisfies one, gp3 the other, io2 both.
</details>

---

**Q7.** A company is decommissioning its physical tape library but wants to keep its existing backup software and workflows, writing backups to AWS instead. What should be deployed?

- **A.** AWS DataSync
- **B.** Volume Gateway in stored mode
- **C.** Tape Gateway
- **D.** S3 File Gateway

<details><summary>Answer</summary>

**C.** Tape Gateway presents a virtual tape library over iSCSI, so existing backup software sees tapes and keeps working while data lands in S3 and Glacier.

- **A** — DataSync is a bulk transfer service; it doesn't emulate tape and wouldn't integrate with backup software.
- **B** — Volume Gateway presents block volumes, not tapes. The backup software would need reconfiguration.
- **D** — File Gateway presents NFS/SMB file shares, again requiring the backup workflow to change.

**Pattern:** "existing backup software" plus "tape" is Tape Gateway's exact purpose. The phrase "keep existing workflows" is the signal.
</details>

---

**Q8.** An unencrypted EBS volume attached to a production instance must be encrypted with minimal data loss. What is the correct procedure?

- **A.** Enable encryption on the existing volume in the console
- **B.** Take a snapshot, copy the snapshot with encryption enabled, create a volume from the encrypted copy, and attach it
- **C.** Create a new encrypted volume and use `rsync` to move the data
- **D.** Enable default encryption for the account, which retroactively encrypts existing volumes

<details><summary>Answer</summary>

**B.** Encryption can't be toggled on an existing volume. The supported path is snapshot → **encrypted copy** of the snapshot → new volume from that copy.

- **A** — there is no such option. EBS encryption is set at creation.
- **C** — technically it would move the data, but it's manual, error-prone, and requires downtime the question wants minimized. The exam prefers the native path.
- **D** — account-level default encryption applies to **newly created** volumes only. It is never retroactive.

**Pattern:** "encrypt something that already exists" almost always means snapshot, copy with encryption, restore. The same shape applies to RDS.
</details>

---

## 8. Before you move on — self-check

- [ ] Which storage services are AZ-scoped, and which are regional?
- [ ] Why is EBS Multi-Attach not the answer to "shared file access"?
- [ ] gp3 vs. gp2 — what changed, and which cost question does it solve?
- [ ] Which EBS types can't be boot volumes?
- [ ] EFS vs. FSx for Windows — the one-word disqualifier
- [ ] Name the four FSx variants and each signature phrase
- [ ] Minimum storage durations for the IA and Glacier classes
- [ ] What makes One Zone-IA safe to use, and when is it reckless?
- [ ] Object Lock Governance vs. Compliance mode
- [ ] Two prerequisites for S3 replication
- [ ] Volume Gateway cached vs. stored — what's the deciding question?
- [ ] How do you encrypt an existing unencrypted volume?

---

**Next:** Module 5 — Databases & Caching (RDS, Aurora, DynamoDB, ElastiCache, and the analytics fork).
