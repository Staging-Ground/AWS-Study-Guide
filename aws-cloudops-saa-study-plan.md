# AWS CloudOps Engineer Associate (SOA-C03) + SAA-C03 — Study Plan

**Target:** AWS Certified CloudOps Engineer - Associate (SOA-C03) and AWS Certified Solutions Architect - Associate (SAA-C03)
**Schedule:** both exams in 3–4 weeks
**Format:** Markdown modules + Lucid diagrams
**Legend:** `[CloudOps]` = CloudOps Engineer Associate relevant · `[SAA]` = Solutions Architect Associate · `[BOTH]`

> **Exam alignment:** The Cloud Deployment and Operations course's "AWS SysOps" target maps to the current **AWS Certified CloudOps Engineer - Associate (SOA-C03)** exam. AWS renamed the certification from SysOps Administrator Associate; SOA-C03 is its current exam version. The AWS Cloud Architecture course's certification target is **AWS Certified Solutions Architect - Associate (SAA-C03)**. Cloud Practitioner (CCP) is a separate foundational certification and is not one of these two targets.

### Official blueprint crosswalk

The existing modules share foundational services, but the two exams test them from different angles: SAA emphasizes architecture selection; CloudOps emphasizes configuration, operations, monitoring, and troubleshooting.

| Exam and domain | Weight | Primary modules |
|---|---:|---|
| SOA-C03 — Monitoring, Logging, Analysis, Remediation, Performance Optimization | 22% | 3, 4, 5, 6, 9, 11, 12 |
| SOA-C03 — Reliability and Business Continuity | 22% | 3, 4, 5, 7, 12 |
| SOA-C03 — Deployment, Provisioning, Automation | 22% | 2, 3, 9, 12 |
| SOA-C03 — Security and Compliance | 16% | 1, 8, 9, 10, 12 |
| SOA-C03 — Networking and Content Delivery | 18% | 2, 9, 12 |
| SAA-C03 — Design Secure Architectures | 30% | 1, 2, 8, 12 |
| SAA-C03 — Design Resilient Architectures | 26% | 3, 5, 6, 7, 12 |
| SAA-C03 — Design High-Performing Architectures | 24% | 2, 3, 4, 5, 6, 11, 12 |
| SAA-C03 — Design Cost-Optimized Architectures | 20% | 2, 3, 4, 5, 10, 11, 12 |

Use the official [SOA-C03 exam guide](https://docs.aws.amazon.com/aws-certification/latest/sysops-administrator-associate-03/sysops-administrator-associate-03.html) and [SAA-C03 exam guide](https://docs.aws.amazon.com/aws-certification/latest/solutions-architect-associate-03/solutions-architect-associate-03.html) as the final scope authority. The CloudOps exam tests operational troubleshooting beyond architecture choice, so practice identifying symptoms, using logs/metrics, making a change, and verifying recovery.

---

## How this is built

Every module follows the same shape:

1. **Problem it solves** — one paragraph, no service names in the first sentence
2. **Options table** — side-by-side comparison of the services that compete for this job
3. **Discriminators** — the trigger phrases in exam wording that select one option over the others
4. **Diagram** — Lucid architecture diagram and/or decision-tree mind map
5. **Scenario drills** — question-and-answer scenarios with why-each-distractor-fails reasoning; the count varies by module, with larger dedicated practice sets in Modules 11 and 12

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

## Module 2 — Networking `[SAA heavy, CloudOps heavy]`

**Scope**
- VPC anatomy: CIDR, subnets, route tables, IGW, NAT gateway/instance, ENIs
- Public vs. private subnet — the actual definition (route table, not a checkbox)
- Security groups vs. NACLs: stateful vs. stateless, allow-only vs. allow+deny
- NAT gateway placement, AZ affinity, cost model ⚔️
- NAT gateway cost trade-offs: additional hourly charges vs. cross-AZ transfer charges; no layout is universally cheapest
- VPC endpoints: gateway (S3, DynamoDB) vs. interface (PrivateLink)
- VPC peering vs. Transit Gateway vs. PrivateLink — the three "connect things" answers
- Hybrid: Site-to-Site VPN vs. Direct Connect vs. DX + VPN backup ⚔️
- Route 53: hosted zones, record types, alias vs. CNAME, health checks
- Route 53 routing policies: simple, weighted, latency, failover, geolocation, geoproximity, multivalue
- Route 53 Resolver query logging and DNS Firewall
- Egress-only internet gateways (IPv6), zonal vs. regional NAT gateways, VPC IPAM, secondary CIDRs
- AWS RAM (VPC sharing, transit gateway sharing), transit gateway route tables and appliance mode, Client VPN
- VPC Reachability Analyzer and Network Access Analyzer
- CloudFront: origins, OAC, cache behaviors, signed URLs vs. signed cookies
- Global Accelerator vs. CloudFront
- Operational troubleshooting: VPC Flow Logs, route-table and security-group/NACL diagnosis, DNS resolution, hybrid connectivity, CloudWatch network monitoring, and CloudFront cache invalidation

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

## Module 3 — Compute `[BOTH; CloudOps heavy]`

**Scope**
- EC2 instance families (T/M/C/R/I/G/X) and what workload each signals
- Compute performance tuning with CloudWatch metrics, resource tags, and Compute Optimizer recommendations
- Purchase options: On-Demand, Reserved (Standard vs. Convertible), Savings Plans, Spot, Dedicated Host vs. Dedicated Instance ⚔️
- Placement groups: cluster, spread, partition
- AMIs, user data, instance metadata service (IMDSv2)
- AMI creation and maintenance with EC2 Image Builder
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

## Module 4 — Storage `[BOTH; CloudOps moderate]`

**Scope**
- Instance store vs. EBS vs. EFS vs. FSx vs. S3 — the four-way fork
- EBS volume types (gp3, gp2, io1/io2, st1, sc1), IOPS vs. throughput, Multi-Attach
- EBS snapshots, fast snapshot restore, encryption, resizing
- EFS: performance/throughput modes, lifecycle to IA, cross-AZ by default
- FSx variants: Windows File Server, Lustre, NetApp ONTAP, OpenZFS
- Amazon S3 Files: shared file-system access to S3 data; compare its characteristics with EFS and FSx
- S3: buckets, keys, durability, consistency, versioning, MFA delete
- S3 storage classes: Standard, Intelligent-Tiering, Standard-IA, One Zone-IA, Glacier Instant/Flexible/Deep Archive ⚔️
- Lifecycle policies, transition rules, minimum storage durations, retrieval fees
- S3 security: bucket policies, ACLs, Block Public Access, presigned URLs
- S3 features: Transfer Acceleration, Multipart Upload, Replication (CRR/SRR), Object Lock, Requester Pays
- Storage Gateway: File, Volume (cached/stored), Tape
- FSx backups and versioning: shadow copies, ONTAP/OpenZFS snapshots, AWS Backup
- **Storage economics (§5):** the 128 KB minimum, archive per-object overhead, retrieval break-even points, silent costs (incomplete multipart uploads, noncurrent versions, delete markers), the Intelligent-Tiering monitoring fee, and the 2024 lifecycle default for small objects ⚔️
- Operational performance checks: EBS metrics and volume tuning; S3 transfer and lifecycle optimization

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

## Module 5 — Databases & Caching `[SAA heavy, CloudOps moderate]`

**Scope**
- RDS engines, Multi-AZ vs. read replicas (**different problems** — availability vs. scale) ⚔️
- RDS Proxy, automated backups vs. snapshots, encryption, IAM auth
- RDS monitoring and operational performance tuning, including CloudWatch metrics, Performance Insights/database insights, proactive recommendations, and RDS Proxy
- Aurora: cluster architecture, storage layer, replicas, Global Database, Serverless v2, Aurora endpoints
- DynamoDB: partition/sort keys, capacity modes (on-demand vs. provisioned + auto scaling), LSI vs. GSI, DAX, Streams, TTL, Global Tables
- ElastiCache: Redis vs. Memcached, cluster mode, caching strategies (lazy loading, write-through)
- Redshift, Athena, EMR, Glue, and AWS Quick/Quick Sight — analytics vs. OLTP fork and current service naming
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

## Module 6 — Decoupling & Event-Driven `[SAA heavy, CloudOps selected event automation]`

**Scope**
- Why decouple: the tight-coupling failure modes the exam describes
- SQS: standard vs. FIFO, visibility timeout, long polling, DLQ, delay queues, message retention
- SNS: topics, subscriptions, fanout, filter policies, FIFO topics
- Amazon SES: application email, reputation metrics, sandbox, event destinations
- SQS + SNS fanout pattern — a named pattern the exam expects you to recognize
- EventBridge: event buses, rules, schemas, scheduled events, third-party sources
- Kinesis Data Streams (shards, retention) vs. Amazon Data Firehose (formerly Kinesis Data Firehose) vs. Managed Service for Apache Flink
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

## Module 7 — Resilience, HA & Disaster Recovery `[BOTH; CloudOps heavy]`

**Scope**
- Load balancers: ALB vs. NLB vs. GWLB vs. CLB — layer, protocol, target types
- Listener rules, target groups, health checks, sticky sessions, cross-zone load balancing
- Connection draining / deregistration delay
- ASG + ELB integration, health check types (EC2 vs. ELB)
- Multi-AZ patterns per service (EC2, RDS, EFS, ALB)
- Multi-Region patterns: Route 53 failover, Aurora Global, DynamoDB Global Tables, S3 CRR
- **RTO and RPO** — definitions and how scenarios encode them
- The four DR strategies: Backup & Restore, Pilot Light, Warm Standby, Multi-Site Active/Active — cost vs. RTO curve ⚔️
- Standby-Region quota and capacity planning; validate Service Quotas and production-scale readiness before a DR event
- AWS Backup (including restore testing), fault isolation boundaries, static stability
- Amazon Application Recovery Controller: zonal shift, zonal autoshift, routing controls, Region switch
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

## Module 8 — Security `[BOTH; CloudOps heavy]`

**Scope**
- Encryption at rest vs. in transit — per service
- KMS: customer managed vs. AWS managed vs. AWS owned keys, key policies, envelope encryption, key rotation, multi-Region keys
- CloudHSM vs. KMS (the FIPS 140-2 Level 3 / dedicated tenancy tell)
- Secrets Manager vs. SSM Parameter Store ⚔️ (rotation + cost is the tell)
- ACM: certificate provisioning, where certs can terminate
- WAF (rules, web ACLs, rate limiting) vs. Shield Standard vs. Shield Advanced
- GuardDuty vs. Inspector vs. Macie vs. Detective vs. Security Hub — five services people blur together
- IAM Access Analyzer, IAM Policy Simulator, Config rules for compliance, and the current AWS Continuum name for the exam guide's AWS Security Agent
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

## Module 9 — Observability, Ops & IaC `[BOTH; CloudOps heavy]`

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
- CloudWatch dashboards and agent-based metrics/logs for EC2 and container workloads; CloudWatch network monitoring; EventBridge-driven notifications and remediation
- Troubleshooting workflows: correlate metrics, CloudTrail, VPC Flow Logs, ELB access/WAF/CloudFront/container logs, and VPN/Direct Connect metrics; verify remediation
- EventBridge rule troubleshooting, Systems Manager Automation, Kiro, and AWS DevOps Agent as operational-assistance examples
- Deployment and automation operations: diagnose CloudFormation failures, use Systems Manager runbooks, and manage Git/Terraform-based deployments (remote state and locking)
- StackSets permission models and AWS RAM (copy vs. share)
- Amazon Managed Service for Prometheus, Amazon Managed Grafana, Container Insights, and monitoring Amazon Bedrock workloads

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

## Module 10 — Cost, Billing & Governance `[SAA moderate; CloudOps selected cost optimization]`

> This module is primarily SAA preparation. For SOA-C03, focus on implementing cost and performance optimizations (for example, right-sizing and network-cost choices); detailed billing, support-plan, and cost-analysis content is not a CloudOps exam objective.

**Scope**
- The AWS pricing philosophy: pay-as-you-go, pay less by reserving, pay less per unit as you use more
- What is actually free vs. charged (the classic traps: data transfer *in* is free, *out* is charged; cross-AZ transfer is charged both directions; inter-region transfer charged)
- **Data transfer cost model** — compare NAT Gateway hourly, processing, cross-AZ, and egress charges for the stated volume; avoid a universal "per AZ is cheaper" rule ⚔️
- Compute pricing: On-Demand, Reserved Instances (payment options, terms), Savings Plans (Compute vs. EC2 Instance vs. SageMaker), Spot
- Storage pricing: per-GB, request charges, retrieval fees, minimum durations, early deletion charges
- Cost Explorer, AWS Budgets, budget actions, Cost & Usage Report, Cost Anomaly Detection
- Billing Conductor, consolidated billing and volume discount aggregation
- AWS Organizations: OUs, SCPs, consolidated billing, tag policies
- Control Tower, landing zones, guardrails
- **Cost allocation tagging in practice (§6):** activation and backfill, case sensitivity and propagation, schema design, the enforcement ladder (Config → tag policies → SCPs → IaC default tags), Cost Categories and split charge rules, coverage measurement, rollout order
- Trusted Advisor security findings and remediation
- Pricing Calculator, Migration Evaluator
- Well-Architected cost optimization pillar: right-sizing, elasticity, managed services

**Key discriminations**
- Savings Plans vs. Reserved Instances (flexibility vs. specificity)
- SCP vs. IAM policy (guardrail vs. grant — SCPs never grant permissions)
- Cost Explorer vs. CUR vs. Budgets (visualize vs. raw detail vs. alert)
- Trusted Advisor vs. Compute Optimizer vs. Well-Architected Tool

**Diagrams**
- Data transfer cost map — annotated VPC showing exactly which arrows cost money (**this one will earn its keep**)
- Organizations structure with OUs and SCP inheritance
- Purchase-option decision tree (mind map)

**Est. time:** 5–6 hrs

---

## Module 11 — Migration, Data Transfer & Ingestion `[SAA + selected CloudOps topics]`

**Completed:** [Module 11 study module](./module-11-migration-and-data-transfer.md). Covers migration strategy, server/data/database transfer choices, the Snowball vs. DataSync vs. Direct Connect bandwidth/deadline fork, ingestion and transformation, operational checks, and 12 explained scenario questions.

**Exam answer vs. real world:** SAA-C03's in-scope list still names Snow Family, Application Migration Service and Application Discovery Service, so the module teaches those as the exam answers. A table at the top lists what changed in real life (Snowball Edge and Migration Hub closed to new customers, MGN renamed AWS Transform MGN, DMS Fleet Advisor discontinued).

**Exam emphasis:** SAA-C03 data ingestion, migration, storage-cost, and database-migration objectives; selected SOA-C03 S3 transfer-performance objectives. SOA study remains operational rather than hybrid-network design.

**Est. time:** 4–5 hrs

---

## Module 12 — Capstone: Reference Architectures & Mixed Review

**Completed:** [Module 12 capstone](./module-12-capstone-reference-architectures.md). Includes six reference architectures—three-tier HA, serverless web, decoupled processing, hybrid connectivity, multi-Region, and data lake/analytics—with design decisions and tradeoffs.

**Practice:** 48 interleaved scenario questions, each set in one of the six architectures, with answers and distractor explanations. None repeats a practice-bank question. The answer reveals the exam and objective so you can map misses to a domain and module. These are Q&A drills, not labs.

**Scope note:** The hybrid architecture is primarily SAA-C03 design practice. For SOA-C03, focus on operational configuration and troubleshooting; designing hybrid and multi-VPC networking is outside the SOA-C03 target-candidate scope.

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
| **1** | 1 → **10** → 2 | Foundations, selected cost concepts, then the networking block |
| **2** | 3 → 4 → 5 | Compute, storage, databases — the volume weeks |
| **3** | 6 → 7 → 8 → 9 | Integration, resilience, security, ops. Module 9 will go fast given your background |
| **3.5** | 11 → 12 | Migration, then capstone architectures + mixed drills |

**Exam sequencing:** Do not schedule CCP as part of this plan. After the modules, take separate timed practice exams for SOA-C03 and SAA-C03; schedule each certification exam only after reviewing misses against that exam's blueprint. The exams are distinct Associate-level targets, not a CCP-to-SAA sequence.

**Non-negotiable:** take at least one full-length timed practice exam for each target in the final week, tracing every miss to a module and to the relevant exam domain. Use the official exam guides to identify any remaining gaps.

## Domain-organized practice banks

- [SOA-C03 practice bank](./practice-soa-c03.md) — 33 questions, weighted roughly by official domain (7 / 7 / 7 / 5 / 7), including five Select TWO items.
- [SAA-C03 practice bank](./practice-saa-c03.md) — 28 questions, weighted roughly by official domain (8 / 7 / 7 / 6), including two Select TWO items.

These are question-and-answer practice sets, not labs. Each item identifies its domain objective and includes the correct answer plus a rationale for every option. Wrong answers are written to be plausible, and correct-answer letters are balanced across A–D, so neither the letter nor the obviously silly options will give an answer away. Use them after reviewing the corresponding modules, then revisit the objective and module for any missed questions.

---

