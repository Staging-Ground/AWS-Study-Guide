# Module 7 — Resilience, HA & Disaster Recovery

**Covers:** `[SAA heavy]` + some `[CCP]` · **Est. time:** 5–6 hrs
**Diagrams:**
- [DR Strategy Spectrum](https://lucid.app/lucidchart/32d5d144-80c2-4e7b-81d3-85b52433648e/edit)
- [Three-Tier HA Reference Architecture](https://lucid.app/lucidchart/5784606a-349a-4efa-8471-f05e423378c2/edit)

---

## 1. RTO and RPO — read for these first

Every disaster recovery question hands you one or both of these numbers, and they determine the answer.

- **RTO (Recovery Time Objective)** — how long until service is restored. Measured **forward** from the failure.
- **RPO (Recovery Point Objective)** — how much data you can afford to lose. Measured **backward** from the failure.

A daily backup gives an RPO of up to 24 hours (you lose everything since the last backup) regardless of how fast you restore. Continuous replication gives an RPO near zero. These are independent — a strategy can have a good RPO and a terrible RTO.

**The exam method:** find the stated RTO/RPO and the cost constraint. Exactly one strategy satisfies both. **Over-engineering is scored as wrong** — proposing active/active when the requirement is a four-hour RTO and "minimize cost" is a wrong answer, not a safe one.

---

## 2. The four DR strategies

| Strategy | RTO | RPO | Cost | What runs in the DR Region |
|---|---|---|---|---|
| **Backup & Restore** | Hours–days | Hours | Lowest | **Nothing** |
| **Pilot Light** | Tens of minutes | Minutes | Low | **Data layer only** — servers off |
| **Warm Standby** | Minutes | Seconds | Moderate–high | **Full stack, scaled down and running** |
| **Multi-Site Active/Active** | Near zero | Near zero | Highest | **Full production, serving traffic** |

**Pilot Light vs. Warm Standby** is the pair most often confused. Pilot light keeps only the database replicating; compute exists as AMIs/templates but is **switched off** and must be started. Warm standby has everything **already running** — just undersized — so it can accept traffic immediately and then scale up. The deciding question: *can the DR site serve a request right now, without starting anything?* Yes → warm standby. No → pilot light.

**Signal phrases:**
- "lowest cost," "RTO of 24 hours," "non-critical" → **Backup & Restore**
- "data must be current, but we can wait to bring up servers" → **Pilot Light**
- "RTO in minutes," "must take traffic immediately" → **Warm Standby**
- "zero downtime," "no data loss," "cost is not the primary concern" → **Active/Active**

---

## 3. Elastic Load Balancing

| Type | Layer | Protocols | Distinguishing feature |
|---|---|---|---|
| **Application (ALB)** | 7 | HTTP, HTTPS, gRPC | **Path- and host-based routing**, WebSocket, targets can be EC2, IP, Lambda, containers |
| **Network (NLB)** | 4 | TCP, UDP, TLS | **Millions of req/sec, ultra-low latency, STATIC IP / Elastic IP per AZ** |
| **Gateway (GWLB)** | 3 | IP | Inserts **third-party virtual appliances** (firewalls, IDS/IPS) into the traffic path |
| **Classic (CLB)** | 4/7 | Legacy | Never the right answer on a new design |

**The two tells that decide almost every load balancer question:**
- **"Static IP address"** or **"UDP"** → **NLB**. ALB's IPs are dynamic.
- **"Route `/api` to one target group and `/images` to another"** or **host headers** → **ALB**.
- **"Inspect traffic with a third-party firewall appliance"** → **GWLB**.

### Mechanics

- **Target groups** hold the backends; **listener rules** decide which target group gets a request.
- **Health checks** — configurable path, interval, healthy/unhealthy thresholds. A target failing health checks is removed from rotation.
- **Cross-zone load balancing** — distributes evenly across *all* targets in all AZs. **On by default for ALB (free); off by default for NLB** (and incurs cross-AZ charges when enabled).
- **Sticky sessions (session affinity)** — binds a client to one target. Works, but undermines even distribution and still loses the session if that target dies. Externalizing session state is the better answer.
- **Deregistration delay / connection draining** — lets in-flight requests finish before a target is removed. Default 300 seconds.
- **SSL/TLS termination** at the load balancer using ACM certificates; **SNI** supports multiple certificates on one listener.

---

## 4. High availability patterns per service

| Layer | HA mechanism |
|---|---|
| **DNS** | Route 53 (inherently highly available), health checks + failover routing |
| **Edge** | CloudFront (global, multiple edge locations) |
| **Load balancing** | ELB spans multiple AZs by design |
| **Compute** | ASG across multiple AZs, health check type **ELB** |
| **Database** | RDS Multi-AZ; Aurora (6 copies / 3 AZs); DynamoDB (inherently multi-AZ) |
| **File storage** | EFS (regional); EBS is **single-AZ** — snapshot for durability |
| **Object storage** | S3 (multi-AZ by default except One Zone-IA) |
| **Cache** | ElastiCache for Redis with Multi-AZ and automatic failover |
| **NAT** | One NAT Gateway **per AZ** |

**The pattern to internalize:** high availability comes from *removing single points of failure at every layer*. Exam questions frequently give you an architecture with one weak link and ask what to change. Scan the layers in the order above.

---

## 5. Multi-AZ vs. Multi-Region

| | Multi-AZ | Multi-Region |
|---|---|---|
| Protects against | Data center or AZ failure | **Regional** outage, regulatory isolation |
| Latency between | Single-digit ms | Tens to hundreds of ms |
| Complexity | Low — many services do it natively | High — replication, DNS, data sovereignty |
| Cost | Moderate | High |

**Multi-AZ is the default answer for "high availability."** Multi-Region is only correct when the scenario says *Region* failure, global user latency, or a data residency requirement. Reaching for multi-Region on an AZ-level question is a common over-engineering error.

### Multi-Region building blocks

- **Route 53** failover, latency, or geolocation routing
- **Aurora Global Database** — sub-second replication, cross-Region failover under a minute
- **DynamoDB Global Tables** — multi-active, multi-Region
- **S3 Cross-Region Replication** — requires versioning on both buckets
- **AMI and snapshot copies** to the DR Region
- **CloudFormation StackSets** to deploy identical infrastructure

---

## 6. Additional resilience concepts

- **Static stability** — the system keeps working during a failure without needing to make changes (e.g. pre-provisioned capacity in each AZ rather than scaling up after one dies). Over-provision slightly so failover doesn't depend on a control-plane action.
- **Fault isolation boundaries** — AZ, Region, and account. The account is the strongest.
- **Decoupling as resilience** — a queue between components means a downstream failure doesn't take down the upstream (Module 6).
- **Retries with exponential backoff and jitter** — prevents thundering herd on recovery.
- **Idempotency** — safe to retry, which matters given at-least-once delivery.
- **AWS Backup** — centralized, policy-driven backup across EBS, RDS, DynamoDB, EFS, FSx, Storage Gateway, with cross-Region and cross-account copy. "Centrally manage and audit backups across services" → AWS Backup.
- **AWS Elastic Disaster Recovery (DRS)** — continuous block-level replication from on-prem or another cloud into AWS, with fast failover. "Minimize RTO for on-premises servers."

---

## 7. Discriminators — quick recall

| If the scenario says… | The answer is… |
|---|---|
| RTO 24 hours, lowest cost | **Backup & Restore** |
| Data current, servers can be started on demand | **Pilot Light** |
| RTO of minutes, must take traffic immediately | **Warm Standby** |
| Zero downtime, no data loss, cost secondary | **Multi-Site Active/Active** |
| Static IP for firewall allowlisting | **NLB** |
| UDP or non-HTTP protocol | **NLB** |
| Route by URL path or host header | **ALB** |
| Insert a third-party firewall appliance | **Gateway Load Balancer** |
| App is hung but instances stay in service | **ASG health check type → ELB** |
| Sessions lost when instances are replaced | **Externalize session state** |
| In-flight requests dropped during scale-in | **Deregistration delay / connection draining** |
| Survive an AZ failure | **Multi-AZ** |
| Survive a Region failure | **Multi-Region** |
| Relational, multi-Region, RTO under a minute | **Aurora Global Database** |
| NoSQL, multi-Region, active-active | **DynamoDB Global Tables** |
| Centrally manage backups across many services | **AWS Backup** |
| Replicate on-prem servers into AWS for DR | **Elastic Disaster Recovery** |
| Avoid overwhelming a recovering service | **Exponential backoff with jitter** |

---

## 8. Scenario drills

---

**Q1.** A company requires an RPO of 5 minutes and an RTO of 30 minutes for a critical application, while keeping costs as low as possible given those targets. What DR strategy should be used?

- **A.** Backup & Restore
- **B.** Pilot Light
- **C.** Warm Standby
- **D.** Multi-Site Active/Active

<details><summary>Answer</summary>

**B.** Pilot Light keeps the database replicating continuously (satisfying a 5-minute RPO) while compute stays off until needed. Starting instances from AMIs and repointing DNS fits comfortably inside 30 minutes, at far lower cost than a running standby.

- **A** — backups alone can't achieve a 5-minute RPO, and rebuilding from scratch far exceeds a 30-minute RTO.
- **C** — Warm Standby would meet both targets but costs considerably more by running the full stack continuously. The question asks for the lowest cost *that meets* the targets.
- **D** — active/active is the most expensive option by a wide margin and vastly overshoots a 30-minute RTO.

**Pattern:** find the cheapest strategy that clears both numbers. Over-engineering is a wrong answer, not a cautious one.
</details>

---

**Q2.** A gaming company needs a load balancer for a UDP-based service, and enterprise customers must allowlist fixed IP addresses in their firewalls. What should be used?

- **A.** Application Load Balancer
- **B.** Network Load Balancer
- **C.** Classic Load Balancer
- **D.** Gateway Load Balancer

<details><summary>Answer</summary>

**B.** NLB operates at layer 4, supports UDP, and provides a static IP (or an Elastic IP you assign) per Availability Zone.

- **A** — ALB is HTTP/HTTPS only; it cannot carry UDP, and its IP addresses change over time.
- **C** — CLB supports neither UDP nor static IPs, and is legacy regardless.
- **D** — GWLB exists to route traffic through virtual appliances, not to serve application clients.

**Pattern:** "static IP" and "UDP" each independently point to NLB. Together, it's unambiguous.
</details>

---

**Q3.** During scale-in events, users report failed requests. Instances are being terminated while still processing requests. What should be configured?

- **A.** Increase the ASG cooldown period
- **B.** Enable sticky sessions on the load balancer
- **C.** Configure a deregistration delay on the target group
- **D.** Change the health check type to ELB

<details><summary>Answer</summary>

**C.** Deregistration delay (connection draining) stops new requests going to a target while letting in-flight requests complete before termination.

- **A** — cooldown governs the interval between scaling *activities*. It has no effect on how an individual instance shuts down.
- **B** — sticky sessions bind clients to targets; when the target goes away the problem is worse, not better.
- **D** — the ELB health check catches unhealthy instances. These instances are healthy — they're being deliberately terminated.

**Pattern:** "requests dropped during termination" → deregistration delay. Compare with the Module 3 lifecycle hook question: hooks are for *your* work before termination, deregistration delay is for *in-flight requests*.
</details>

---

**Q4.** An application currently runs in a single Availability Zone with an EC2 instance, an EBS volume, and an RDS single-AZ instance. It must survive the loss of an Availability Zone. What changes are needed?

- **A.** Take more frequent EBS snapshots
- **B.** Deploy an ASG across two AZs behind an ALB, enable RDS Multi-AZ, and move shared files to EFS
- **C.** Enable RDS Multi-AZ only
- **D.** Move the instance to a larger instance type in the same AZ

<details><summary>Answer</summary>

**B.** Every layer needs redundancy: compute (ASG across AZs behind an ALB), database (Multi-AZ), and shared storage (EFS, since EBS is AZ-scoped).

- **A** — snapshots improve *durability*, not availability. You'd still be down while restoring.
- **C** — the database survives, but compute is still single-AZ, so the application is down anyway.
- **D** — a bigger instance in the same AZ fails identically when that AZ fails.

**Pattern:** scan every layer for a single point of failure. Partial answers that fix one tier are the standard distractors.
</details>

---

**Q5.** A retail company runs a critical application and must continue serving customers even if an entire AWS Region becomes unavailable, with no data loss. Budget is not a primary concern. What should be implemented?

- **A.** Multi-AZ deployment in a single Region
- **B.** Pilot light in a second Region
- **C.** Multi-site active/active across two Regions with DynamoDB Global Tables
- **D.** Daily cross-Region snapshot copies

<details><summary>Answer</summary>

**C.** Active/active across Regions with multi-active data replication delivers near-zero RTO and RPO. Losing a Region removes capacity rather than availability.

- **A** — Multi-AZ protects against AZ failure only. A regional outage takes down everything.
- **B** — pilot light involves a failover delay and some replication lag, which conflicts with "continue serving" and "no data loss."
- **D** — daily snapshots imply an RPO of up to 24 hours, the opposite of the requirement.

**Pattern:** "Region unavailable" plus "no data loss" plus "budget not a concern" is the one case where active/active is correct. Watch for the cost constraint that usually rules it out.
</details>

---

**Q6.** An Auto Scaling group is configured with cross-zone load balancing disabled on its Network Load Balancer. One AZ has 8 instances and another has 2. What is the effect?

- **A.** Traffic is distributed evenly across all 10 instances
- **B.** Each AZ receives roughly 50% of traffic, so the 2 instances handle far more load each
- **C.** The NLB automatically rebalances instances across AZs
- **D.** The 2 instances are marked unhealthy

<details><summary>Answer</summary>

**B.** With cross-zone load balancing off, the load balancer distributes traffic evenly **across AZs**, not across targets. Each AZ's share is then split among however many targets it has, so the two instances each absorb four times the load.

- **A** — that's the behavior *with* cross-zone enabled, which the question says is disabled.
- **C** — the load balancer doesn't move or launch instances; that's the ASG's job.
- **D** — uneven load doesn't itself make targets unhealthy, though it could eventually cause health check failures under overload.

**Pattern:** cross-zone is **on by default for ALB (free)** and **off by default for NLB**. That asymmetry is the question.
</details>

---

**Q7.** A company must centrally manage and audit backups for EBS volumes, RDS databases, DynamoDB tables, and EFS file systems across multiple accounts, with copies in a second Region. What should be used?

- **A.** Custom Lambda functions triggered by EventBridge schedules
- **B.** AWS Backup with backup plans and cross-Region copy
- **C.** Manual snapshots on a schedule
- **D.** S3 Cross-Region Replication

<details><summary>Answer</summary>

**B.** AWS Backup applies policy-driven backup plans across all these services, supports cross-Region and cross-account copy, and provides central auditing and compliance reporting.

- **A** — building it yourself is possible but contradicts "centrally manage" and adds significant operational burden and audit gaps.
- **C** — manual snapshots don't scale across services and accounts, and provide no central audit trail.
- **D** — CRR replicates S3 objects only. None of the listed services are S3.

**Pattern:** "centrally manage backups across multiple services" is AWS Backup's defining purpose.
</details>

---

**Q8.** A three-tier application stores user session data in memory on web servers. During an AZ failure, users in the surviving AZ remain logged in but users whose sessions were in the failed AZ are logged out. What is the correct architectural fix?

- **A.** Enable sticky sessions on the ALB
- **B.** Store sessions in ElastiCache with Multi-AZ enabled
- **C.** Increase the number of instances per AZ
- **D.** Use an NLB instead of an ALB

<details><summary>Answer</summary>

**B.** Externalizing sessions to a Multi-AZ ElastiCache cluster makes the web tier stateless, so any surviving instance in any AZ can serve any user.

- **A** — sticky sessions make this *worse*: they bind users to a specific instance, so losing it means losing the session with no fallback.
- **C** — more instances in each AZ doesn't help when the sessions in the failed AZ were only ever held in that AZ's memory.
- **D** — the load balancer type is irrelevant to where session state lives.

**Pattern:** this ties Module 5's caching material to resilience. Stateless tiers are what make both auto scaling and AZ failure survivable.
</details>

---

## 9. Before you move on — self-check

- [ ] Define RTO and RPO, and say which direction each is measured
- [ ] Name the four DR strategies in order of cost, with rough RTO for each
- [ ] Pilot light vs. warm standby — the one question that separates them
- [ ] Two phrases that mean NLB rather than ALB
- [ ] What does Gateway Load Balancer exist for?
- [ ] Cross-zone load balancing — default state for ALB vs. NLB, and the cost implication
- [ ] Deregistration delay vs. lifecycle hook — what does each protect?
- [ ] Why are sticky sessions an inferior answer to externalizing state?
- [ ] When is Multi-Region actually required rather than Multi-AZ?
- [ ] What is static stability, and what design does it imply?
- [ ] Which service centrally manages backups across EBS, RDS, DynamoDB, and EFS?

---

**Next:** Module 8 — Security (KMS, Secrets Manager, WAF/Shield, and the five detection services people blur together).
