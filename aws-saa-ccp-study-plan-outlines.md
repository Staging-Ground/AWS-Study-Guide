# AWS SAA-C03 + Cloud Practitioner — Study Plan Outlines

**Target:** both exams in 3–4 weeks
**Format:** Markdown modules + Lucid diagrams
**Legend:** `[CCP]` = Cloud Practitioner relevant · `[SAA]` = Solutions Architect Associate · `[BOTH]`

---

## How this is built

Every module follows the same shape:

1. **Problem it solves** — one paragraph, no service names in the first sentence
2. **Options table** — side-by-side comparison of the services that compete for this job
3. **Discriminators** — the trigger phrases in exam wording that select one option over the others
4. **Diagram** — Lucid architecture diagram and/or decision-tree mind map
5. **Scenario drills** — 6–8 questions in your practice-quiz format, each with why-each-distractor-fails reasoning

**Recurring theme flagged throughout:** *pillar collision*. Most SAA questions put two Well-Architected pillars in tension (cost vs. resilience, performance vs. operational burden) and the right answer is the one that satisfies the constraint the scenario actually states. Your NAT gateway question is exactly this. I'll tag these `⚔️` wherever they appear.

---

## Module 1 — Foundations & Identity `[BOTH]`

**Scope**
- Regions, Availability Zones, Local Zones, Wavelength, edge locations — and what "AZ" actually guarantees
- Well-Architected Framework: the 6 pillars, and how each one phrases a question
- Shared Responsibility Model — the "of the cloud" vs. "in the cloud" line, per service type
- IAM: users, groups, roles, policies, trust policies, permission boundaries
- Policy evaluation logic: explicit deny > explicit allow > implicit deny
- IAM roles for EC2 (instance profiles) vs. long-lived access keys
- Identity federation, IAM Identity Center, STS / AssumeRole

**Key discriminations**
- Role vs. user vs. access key — when each is correct
- Identity-based vs. resource-based policies (S3 bucket policy, KMS key policy)
- Multi-AZ vs. Multi-Region — what failure each actually protects against

**Diagrams**
- Global infrastructure hierarchy (Region → AZ → data center → edge)
- IAM policy evaluation flowchart
- Shared responsibility split by service model (EC2 vs. RDS vs. Lambda vs. S3)

**Your leverage:** OpenShift RBAC (roles, rolebindings, service accounts) maps well onto IAM roles and instance profiles. **Where it misleads:** IAM has no "namespace" scoping and evaluates *all* attached policies together with deny-wins — this trips up people coming from k8s RBAC.

**Est. time:** 3–4 hrs

---

## Module 2 — Networking `[SAA heavy, CCP light]`

**Scope**
- VPC anatomy: CIDR, subnets, route tables, IGW, NAT gateway/instance, ENIs
- Public vs. private subnet — the actual definition (route table, not a checkbox)
- Security groups vs. NACLs: stateful vs. stateless, allow-only vs. allow+deny
- NAT gateway placement, AZ affinity, cost model ⚔️
- VPC endpoints: gateway (S3, DynamoDB) vs. interface (PrivateLink)
- VPC peering vs. Transit Gateway vs. PrivateLink — the three "connect things" answers
- Hybrid: Site-to-Site VPN vs. Direct Connect vs. DX + VPN backup ⚔️
- Route 53: hosted zones, record types, alias vs. CNAME, health checks
- Route 53 routing policies: simple, weighted, latency, failover, geolocation, geoproximity, multivalue
- CloudFront: origins, OAC, cache behaviors, signed URLs vs. signed cookies
- Global Accelerator vs. CloudFront

**Key discriminations**
- Peering vs. TGW vs. PrivateLink (transitive routing is the tell)
- Gateway endpoint vs. interface endpoint (cost + which services)
- SG vs. NACL (return traffic is the tell)
- CloudFront vs. Global Accelerator (cacheable HTTP vs. TCP/UDP + static IPs)
- Which Route 53 policy for which requirement — this one is nearly guaranteed on the exam

**Diagrams**
- Full VPC anatomy — public/private subnets across 2 AZs, NAT per AZ, IGW, route tables shown
- Hybrid connectivity: DX with VPN failover
- Transit Gateway hub-and-spoke vs. peering mesh (side by side)
- Route 53 routing policy decision tree (mind map)

**Est. time:** 6–8 hrs — **your biggest single block**

---

## Module 3 — Compute `[BOTH]`

**Scope**
- EC2 instance families (T/M/C/R/I/G/X) and what workload each signals
- Purchase options: On-Demand, Reserved (Standard vs. Convertible), Savings Plans, Spot, Dedicated Host vs. Dedicated Instance ⚔️
- Placement groups: cluster, spread, partition
- AMIs, user data, instance metadata service (IMDSv2)
- Auto Scaling groups: launch templates, scaling policies (target tracking, step, scheduled, predictive), health checks, cooldowns, lifecycle hooks
- Containers: ECS (EC2 vs. Fargate launch type), EKS, ECR, App Runner
- Lambda: execution model, cold starts, concurrency (reserved vs. provisioned), limits, VPC-attached Lambda
- Batch, Elastic Beanstalk, Lightsail

**Key discriminations**
- EC2 vs. Fargate vs. Lambda — the operational-burden and runtime-duration tells
- Spot vs. On-Demand vs. Reserved — interruption tolerance and commitment
- ECS vs. EKS — "existing Kubernetes tooling" is the tell
- Beanstalk vs. CloudFormation vs. manual

**Diagrams**
- Compute selection decision tree (mind map) — **high value for recall**
- ASG + ALB across AZs with scaling policy annotations
- EC2 purchase option cost/commitment matrix

**Your leverage:** ECS task definitions ≈ pod specs; EKS is managed control plane only. Your ArgoCD/Kustomize experience maps to EKS + GitOps.

**Est. time:** 5–6 hrs

---

## Module 4 — Storage `[BOTH]`

**Scope**
- Instance store vs. EBS vs. EFS vs. FSx vs. S3 — the four-way fork
- EBS volume types (gp3, gp2, io1/io2, st1, sc1), IOPS vs. throughput, Multi-Attach
- EBS snapshots, fast snapshot restore, encryption, resizing
- EFS: performance/throughput modes, lifecycle to IA, cross-AZ by default
- FSx variants: Windows File Server, Lustre, NetApp ONTAP, OpenZFS
- S3: buckets, keys, durability, consistency, versioning, MFA delete
- S3 storage classes: Standard, Intelligent-Tiering, Standard-IA, One Zone-IA, Glacier Instant/Flexible/Deep Archive ⚔️
- Lifecycle policies, transition rules, minimum storage durations, retrieval fees
- S3 security: bucket policies, ACLs, Block Public Access, presigned URLs
- S3 features: Transfer Acceleration, Multipart Upload, Replication (CRR/SRR), Object Lock, Requester Pays
- Storage Gateway: File, Volume (cached/stored), Tape

**Key discriminations**
- EBS vs. EFS (single-attach block vs. shared POSIX file)
- Which storage class for which access pattern + retrieval SLA — **very high frequency on the exam**
- One Zone-IA vs. Standard-IA (the "recreatable data" tell)
- Storage Gateway type by use case

**Diagrams**
- Storage selection decision tree (mind map)
- S3 lifecycle transition timeline with cost/retrieval annotations
- Storage Gateway hybrid topology

**Est. time:** 5–6 hrs

---

## Module 5 — Databases & Caching `[SAA heavy]`

**Scope**
- RDS engines, Multi-AZ vs. read replicas (**different problems** — availability vs. scale) ⚔️
- RDS Proxy, automated backups vs. snapshots, encryption, IAM auth
- Aurora: cluster architecture, storage layer, replicas, Global Database, Serverless v2, Aurora endpoints
- DynamoDB: partition/sort keys, capacity modes (on-demand vs. provisioned + auto scaling), LSI vs. GSI, DAX, Streams, TTL, Global Tables
- ElastiCache: Redis vs. Memcached, cluster mode, caching strategies (lazy loading, write-through)
- Redshift, Athena, EMR, Glue — analytics vs. OLTP fork
- Purpose-built: DocumentDB, Neptune, Timestream, Keyspaces, QLDB, MemoryDB

**Key discriminations**
- Multi-AZ vs. read replica vs. both — the single most-confused pair in this domain
- RDS vs. Aurora vs. DynamoDB (schema, scale, latency, ops burden)
- Redis vs. Memcached (persistence, replication, data structures)
- Redshift vs. Athena vs. RDS (warehouse vs. query-in-place vs. transactional)
- LSI vs. GSI (created at table creation vs. anytime — the tell)
- Caching layer placement: CloudFront vs. ElastiCache vs. DAX

**Diagrams**
- Database selection decision tree (mind map)
- Multi-AZ vs. read replica architecture (side by side, failover paths drawn)
- Caching layers in a 3-tier app (edge → app → DB)
- Aurora cluster with writer/reader endpoints

**Est. time:** 6–7 hrs

---

## Module 6 — Decoupling & Event-Driven `[SAA heavy]`

**Scope**
- Why decouple: the tight-coupling failure modes the exam describes
- SQS: standard vs. FIFO, visibility timeout, long polling, DLQ, delay queues, message retention
- SNS: topics, subscriptions, fanout, filter policies, FIFO topics
- SQS + SNS fanout pattern — a named pattern the exam expects you to recognize
- EventBridge: event buses, rules, schemas, scheduled events, third-party sources
- Kinesis: Data Streams (shards, retention) vs. Firehose vs. Data Analytics
- Amazon MQ — the "existing JMS/AMQP app" tell
- Step Functions: standard vs. express, orchestration vs. choreography
- API Gateway: REST vs. HTTP vs. WebSocket, throttling, caching, authorizers

**Key discriminations**
- SQS vs. SNS vs. EventBridge (pull queue vs. push pub/sub vs. routing/filtering + SaaS integration)
- Kinesis vs. SQS (ordered replayable stream + multiple consumers vs. one-time work queue)
- Kinesis Data Streams vs. Firehose (custom processing vs. managed delivery to a destination)
- Step Functions vs. Lambda chaining
- SQS FIFO vs. standard (ordering + exactly-once vs. throughput)

**Diagrams**
- Messaging service decision tree (mind map)
- SNS → SQS fanout with multiple consumers
- Event-driven serverless pipeline (API GW → Lambda → SQS → Lambda → DynamoDB)
- Kinesis ingestion + multiple consumer applications

**Est. time:** 4–5 hrs

---

## Module 7 — Resilience, HA & Disaster Recovery `[SAA heavy, some CCP]`

**Scope**
- Load balancers: ALB vs. NLB vs. GWLB vs. CLB — layer, protocol, target types
- Listener rules, target groups, health checks, sticky sessions, cross-zone load balancing
- Connection draining / deregistration delay
- ASG + ELB integration, health check types (EC2 vs. ELB)
- Multi-AZ patterns per service (EC2, RDS, EFS, ALB)
- Multi-Region patterns: Route 53 failover, Aurora Global, DynamoDB Global Tables, S3 CRR
- **RTO and RPO** — definitions and how scenarios encode them
- The four DR strategies: Backup & Restore, Pilot Light, Warm Standby, Multi-Site Active/Active — cost vs. RTO curve ⚔️
- AWS Backup, fault isolation boundaries, static stability
- Decoupling as a resilience tactic (ties back to Module 6)

**Key discriminations**
- ALB vs. NLB (HTTP routing vs. extreme performance / static IP / TCP-UDP)
- Which DR strategy for a stated RTO/RPO + budget — **near-guaranteed question**
- Multi-AZ vs. Multi-Region (what disaster is being survived)
- Stateless vs. session state handling (ElastiCache vs. sticky sessions vs. DynamoDB)

**Diagrams**
- 3-tier HA web app across 2 AZs — the canonical reference architecture (mirrors your practice-quiz diagram)
- DR strategy spectrum: four architectures on one cost/RTO axis
- Multi-region active-active with Route 53 latency routing + Aurora Global
- ALB vs. NLB request path comparison

**Est. time:** 5–6 hrs

---

## Module 8 — Security `[BOTH]`

**Scope**
- Encryption at rest vs. in transit — per service
- KMS: customer managed vs. AWS managed vs. AWS owned keys, key policies, envelope encryption, key rotation, multi-Region keys
- CloudHSM vs. KMS (the FIPS 140-2 Level 3 / dedicated tenancy tell)
- Secrets Manager vs. SSM Parameter Store ⚔️ (rotation + cost is the tell)
- ACM: certificate provisioning, where certs can terminate
- WAF (rules, web ACLs, rate limiting) vs. Shield Standard vs. Shield Advanced
- GuardDuty vs. Inspector vs. Macie vs. Detective vs. Security Hub — five services people blur together
- IAM Access Analyzer, Config rules for compliance
- Cognito user pools vs. identity pools
- Directory Service options

**Key discriminations**
- KMS vs. CloudHSM
- Secrets Manager vs. Parameter Store
- The detection-service five: threat detection vs. vulnerability scanning vs. data classification vs. investigation vs. aggregation
- WAF vs. Shield vs. Network Firewall vs. security groups — which layer

**Diagrams**
- Encryption decision tree (mind map)
- Security services mapped onto the OSI/architecture layers they defend
- Envelope encryption flow (KMS + data key)

**Est. time:** 4–5 hrs

---

## Module 9 — Observability, Ops & IaC `[BOTH]`

**Scope**
- CloudWatch: metrics (standard vs. custom), namespaces, dimensions, resolution
- CloudWatch Logs, log groups, subscription filters, Logs Insights, metric filters
- CloudWatch Alarms, composite alarms, actions
- CloudTrail: management vs. data events, organization trails, log file validation
- **CloudTrail vs. Config vs. CloudWatch** — who did what vs. what is the config vs. how is it performing ⚔️
- X-Ray, distributed tracing
- Systems Manager: Session Manager, Patch Manager, Run Command, Parameter Store, Automation
- CloudFormation: templates, stacks, StackSets, change sets, drift detection, nested stacks
- CDK, SAM, Service Catalog
- CodeCommit / CodeBuild / CodeDeploy / CodePipeline (deployment strategies: in-place, blue/green, canary)

**Key discriminations**
- CloudTrail vs. Config vs. CloudWatch — reliably tested, reliably confused
- Session Manager vs. bastion host vs. SSH keys (the "no inbound ports / no key management" tell)
- CloudFormation vs. Beanstalk vs. CDK vs. Service Catalog
- Deployment strategy by stated downtime tolerance

**Your leverage:** heaviest overlap with your day job. CloudFormation ≈ Kustomize/Helm in role; CodePipeline ≈ Jenkins; blue/green and canary you already know from OpenShift. Mostly vocabulary mapping — should be your fastest module.

**Diagrams**
- Observability stack: which signal comes from which service
- CloudFormation StackSets across accounts/regions

**Est. time:** 3–4 hrs

---

## Module 10 — Cost, Billing & Governance `[CCP heavy, SAA moderate]`

> **Flagged as your largest knowledge gap.** This module gets expanded treatment and I'd recommend doing it *second*, right after Module 1 — not tenth. Cost reasoning is the hidden variable in a large share of SAA scenario questions (your NAT gateway example is a cost question wearing a networking costume), so learning it early makes Modules 2–9 easier rather than harder.

**Scope**
- The AWS pricing philosophy: pay-as-you-go, pay less by reserving, pay less per unit as you use more
- What is actually free vs. charged (the classic traps: data transfer *in* is free, *out* is charged; cross-AZ transfer is charged both directions; inter-region transfer charged)
- **Data transfer cost model** — its own dedicated section, because it silently drives many architecture answers ⚔️
- Compute pricing: On-Demand, Reserved Instances (payment options, terms), Savings Plans (Compute vs. EC2 Instance vs. SageMaker), Spot
- Storage pricing: per-GB, request charges, retrieval fees, minimum durations, early deletion charges
- Cost Explorer, AWS Budgets, budget actions, Cost & Usage Report, Cost Anomaly Detection
- Billing Conductor, consolidated billing and volume discount aggregation
- AWS Organizations: OUs, SCPs, consolidated billing, tag policies
- Control Tower, landing zones, guardrails
- Tagging strategy and cost allocation tags (activated vs. inactive)
- Trusted Advisor: the five check categories, which are free vs. Business+
- **Support plans:** Basic, Developer, Business, Enterprise On-Ramp, Enterprise — response times, TAM availability, cost. Nearly guaranteed on CCP
- Pricing Calculator, Migration Evaluator
- Well-Architected cost optimization pillar: right-sizing, elasticity, managed services

**Key discriminations**
- Savings Plans vs. Reserved Instances (flexibility vs. specificity)
- Which support plan for a stated requirement — pure recall, easy points
- SCP vs. IAM policy (guardrail vs. grant — SCPs never grant permissions)
- Cost Explorer vs. CUR vs. Budgets (visualize vs. raw detail vs. alert)
- Trusted Advisor vs. Compute Optimizer vs. Well-Architected Tool

**Diagrams**
- Data transfer cost map — annotated VPC showing exactly which arrows cost money (**this one will earn its keep**)
- Organizations structure with OUs and SCP inheritance
- Purchase-option decision tree (mind map)
- Support plan comparison matrix

**Est. time:** 5–6 hrs (larger than typical — this is the gap)

---

## Module 11 — Migration & Data Transfer `[BOTH]`

**Scope**
- The 7 Rs migration strategies (rehost, replatform, refactor, repurchase, retire, retain, relocate)
- Application Discovery Service, Migration Hub
- Application Migration Service (MGN), Database Migration Service (DMS) + Schema Conversion Tool
- Snow Family: Snowcone, Snowball Edge (Storage/Compute Optimized), Snowmobile — the "how long would the wire take" calculation ⚔️
- DataSync vs. Storage Gateway vs. Transfer Family (SFTP/FTPS/FTP)
- S3 Transfer Acceleration vs. Snowball vs. Direct Connect — the bandwidth/time/volume fork
- Cloud adoption framework basics `[CCP]`

**Key discriminations**
- Snowball vs. DataSync vs. Direct Connect (data volume ÷ available bandwidth vs. deadline)
- DataSync vs. Storage Gateway (one-time/scheduled transfer vs. ongoing hybrid access)
- DMS homogeneous vs. heterogeneous (SCT is the tell)

**Diagrams**
- Data transfer method decision tree with volume/time thresholds (mind map)
- DMS migration flow with CDC for minimal downtime

**Est. time:** 3 hrs

---

## Module 12 — Capstone: Reference Architectures & Mixed Drills

**Scope** — six reference architectures built end-to-end, each annotated with the design decisions and their alternatives:

1. **Highly available 3-tier web application** — ALB + ASG + RDS Multi-AZ across AZs
2. **Serverless web application** — CloudFront + S3 + API Gateway + Lambda + DynamoDB
3. **Decoupled asynchronous processing** — API GW + SQS + Lambda/ECS workers + S3
4. **Hybrid enterprise architecture** — Direct Connect + VPN backup + TGW + on-prem AD integration
5. **Multi-region active-active** — Route 53 latency routing + Aurora Global + DynamoDB Global Tables + S3 CRR
6. **Data lake / analytics** — S3 + Glue + Athena + QuickSight, with Kinesis ingestion

**Then:** 60–80 mixed scenario questions in your practice-quiz format, deliberately shuffled across domains so you practice *identifying which domain a question is in* — that's the skill the real exam actually tests, and studying by module quietly hides it.

**Est. time:** 6–8 hrs

---

## Diagram inventory

**Architecture diagrams (9)**
1. VPC anatomy — multi-AZ, public/private, NAT per AZ
2. 3-tier HA web application
3. Hybrid connectivity — DX + VPN failover
4. Transit Gateway vs. peering (comparison)
5. Multi-region active-active
6. Serverless event-driven pipeline
7. Caching layers in a 3-tier app
8. DR strategy spectrum (4 architectures, one cost/RTO axis)
9. Data transfer cost map — annotated

**Decision-tree mind maps (7)**
10. Compute selection
11. Storage selection
12. Database selection
13. Messaging/integration selection
14. Route 53 routing policy selection
15. Data transfer / migration method selection
16. Encryption & secrets selection

**Supporting (3)**
17. IAM policy evaluation flowchart
18. Shared responsibility by service model
19. Organizations + SCP inheritance

**19 total.** All built in Lucid, linked from the Markdown modules.

---

## Proposed 3.5-week schedule

Assumes ~2 hrs/weekday and ~4 hrs/weekend day. Adjust the ratio, not the sequence.

| Week | Modules | Notes |
|---|---|---|
| **1** | 1 → **10** → 2 | Foundations, then cost early (your gap, and it unlocks everything else), then the networking block |
| **2** | 3 → 4 → 5 | Compute, storage, databases — the volume weeks |
| **3** | 6 → 7 → 8 → 9 | Integration, resilience, security, ops. Module 9 will go fast given your background |
| **3.5** | 11 → 12 | Migration, then capstone architectures + mixed drills |

**Exam sequencing:** sit **CCP at the end of Week 2**. By then you'll have covered essentially all of its content (Modules 1, 3, 4, 10 carry most of it) and it's a meaningful confidence anchor. Then SAA at the end of Week 4 after the capstone drills.

**Non-negotiable:** two full-length timed SAA practice exams in the final week, with every miss traced back to a module. Wrong-answer analysis beats re-reading by a wide margin at this stage.

---

## Open questions before I start writing content

1. **Depth of scenario drills** — 6–8 per module (~90 total) is my default. More? Fewer, in favor of deeper explanations?
2. **Teleprompter scripts** — you normally produce spoken-language scripts alongside course material. Do you want those here, or is this study-for-yourself material where the Markdown is enough?
3. **Lucid organization** — one folder for all 19 diagrams, or a folder per module?
4. **Module 10 placement** — I've moved cost to second in the schedule but left it numbered 10. Want me to renumber so the doc order matches the study order?
