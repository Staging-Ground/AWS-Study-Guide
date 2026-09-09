# Module 10 — Cost, Billing & Governance

**Covers:** `[CCP heavy]` + `[SAA moderate]` · **Est. time:** 5–6 hrs
**Diagrams:**
- [Data Transfer Cost Map](https://lucid.app/lucidchart/bb4b896d-2c50-469f-b76f-f67e51446eb1/edit)
- [Organizations & SCP Inheritance](https://lucid.app/lucidchart/badf1ab3-506e-4e5a-896e-3d8661211fc9/edit)

> **Why this module is second, not tenth.** Cost is not a separate exam domain — it's the tiebreaker inside every other domain. When two answers both satisfy the technical requirement, the cheaper one wins, and the exam expects you to know which one that is without a calculator. Your NAT gateway practice question is the archetype: nothing about it is really about NAT gateways.

---

## 1. The pricing philosophy

Three sentences AWS repeats, and the exam expects you to recognize:

1. **Pay-as-you-go** — pay only for what you consume, no upfront commitment required
2. **Save when you commit** — Reserved Instances and Savings Plans trade flexibility for a discount
3. **Pay less as you use more** — volume tiering (S3 storage, data transfer out)

**What you're actually billed for**, across nearly every service, reduces to three levers: **compute time**, **storage volume**, and **data transfer out**. When a question asks how to reduce cost, the answer usually pulls one of those three.

### The Free Tier — three distinct kinds `[CCP]`

| Type | Meaning | Examples |
|---|---|---|
| **Always Free** | Never expires | Lambda 1M requests/month, DynamoDB 25 GB storage |
| **12 Months Free** | From account creation | EC2 t2/t3.micro 750 hrs/month, S3 5 GB, RDS 750 hrs |
| **Trials** | Short-term, starts on service activation | Various |

---

## 2. Data transfer — the cost model that drives architecture ⚔️

**This is the highest-leverage section in the module.** Work through the [cost map diagram](https://lucid.app/lucidchart/bb4b896d-2c50-469f-b76f-f67e51446eb1/edit) alongside it.

### Free

- **Data IN from the internet** — always free, in every service
- **Between instances in the same AZ using private IPs** — free
- **S3 and DynamoDB gateway endpoints** — no hourly charge, no per-GB charge
- **Origin fetches from S3 or EC2 to CloudFront** — free
- **Data transferred to most AWS services within the same Region** — generally free

### Charged

| Path | What you pay |
|---|---|
| **Out to the internet** | Per GB, tiered, after the first 100 GB/month free |
| **Cross-AZ, same Region** | Per GB **in BOTH directions** — you pay twice for a round trip |
| **Cross-Region** | Per GB, higher than cross-AZ |
| **Same AZ but via public or Elastic IP** | Charged — the private IP is the free path |
| **NAT Gateway** | Hourly charge **plus** per-GB processing, on top of any egress |
| **Interface VPC endpoint (PrivateLink)** | Hourly per AZ **plus** per-GB |
| **Direct Connect** | Port hours plus data out, but at a **lower** per-GB rate than internet egress |

### The four traps built on this

1. **One NAT Gateway serving multiple AZs.** Looks cheaper (one gateway instead of three). Isn't — every byte from instances in other AZs now crosses an AZ boundary and pays cross-AZ transfer on top of NAT processing. **The cost-optimized answer is one NAT Gateway per AZ**, which is also the more resilient design. This is the rare question where cost and reliability agree, and the exam loves it.

2. **Instances reaching S3 through a NAT Gateway.** Every GB pays NAT processing for no reason. A **gateway VPC endpoint is free** and keeps the traffic on the AWS backbone. "Reduce cost of S3 access from private subnets" → gateway endpoint.

3. **Instances talking to each other over public IPs.** Same AZ, but using the public address means the traffic leaves and re-enters — and gets charged. Use private IPs.

4. **Serving heavy content directly from EC2 or S3.** CloudFront egress is cheaper per GB than direct origin egress, *and* the origin fetch is free. "Reduce data transfer costs for a global audience" → CloudFront.

---

## 3. Compute purchase options ⚔️

| Option | Discount vs On-Demand | Commitment | Use when |
|---|---|---|---|
| **On-Demand** | baseline | None | Unpredictable, short-term, dev/test, spiky |
| **Reserved Instance** | up to ~72% | 1 or 3 years, specific attributes | Steady-state, known instance family |
| **Savings Plans** | up to ~72% | 1 or 3 years, **$/hour commitment** | Steady-state with flexibility needs |
| **Spot** | up to ~90% | None, but **2-minute interruption notice** | Fault-tolerant, stateless, batch, CI, big data |
| **Dedicated Instance** | premium | Optional | Hardware isolation for compliance |
| **Dedicated Host** | premium | Optional | **BYOL** with socket/core-bound licensing, or visibility into physical placement |
| **Capacity Reservation** | **no discount** | None | Guarantee capacity in a specific AZ; billed whether used or not |

### Reserved Instances — the two flavors

- **Standard RI** — biggest discount, locked to instance family. Can change AZ, size within the family (Linux), and networking type. **Can be sold on the RI Marketplace.**
- **Convertible RI** — smaller discount, but can be **exchanged** for a different family, OS, or tenancy. **Cannot be sold on the Marketplace.**

**Payment options:** All Upfront (largest discount) > Partial Upfront > No Upfront (smallest). All three are still a full-term commitment — "No Upfront" doesn't mean "no obligation."

### Savings Plans — the three types

| Type | Flexibility | Discount |
|---|---|---|
| **Compute Savings Plan** | Any instance family, any Region, any OS, any tenancy — **also covers Fargate and Lambda** | Lower |
| **EC2 Instance Savings Plan** | Locked to one instance family in one Region; size and OS flexible | Higher |
| **SageMaker Savings Plan** | SageMaker only | — |

### RI vs. Savings Plans — the discriminator

Both give roughly the same maximum discount. The difference is what you commit to:

- **RI = commit to instance attributes.** Better when you know exactly what you'll run and want the option to sell it later.
- **Savings Plan = commit to a dollar amount per hour.** Better when workloads shift between families, Regions, or into containers/serverless.

**The exam's tell:** "flexibility across instance families/Regions," "we're migrating some workloads to Fargate," or "our usage patterns change" → **Compute Savings Plan**. "Steady, known, unchanging workload, and we may want to resell" → **Standard RI**.

### Spot — what makes a workload eligible

Spot is right when the workload is **interruption-tolerant**: stateless web tiers behind an ASG, batch processing, CI/CD runners, big data (EMR), image/video rendering, test environments. Spot is wrong for anything holding state that can't be checkpointed, databases, or single-instance critical workloads.

**Common combined answer:** a mixed-instances ASG with On-Demand for baseline capacity and Spot for the burst. Recognize it — it shows up as the "most cost-effective while maintaining availability" answer.

---

## 4. Storage cost gotchas

The costs people forget, all of which the exam builds distractors from:

- **Retrieval fees.** Standard-IA, One Zone-IA, and all Glacier tiers charge to *read* data. Frequently-accessed data in IA can cost **more** than Standard.
- **Minimum storage durations.** Standard-IA and One Zone-IA: 30 days. Glacier Instant Retrieval and Glacier Flexible Retrieval: 90 days. Deep Archive: 180 days. Deleting early still bills you for the minimum.
- **Minimum object size.** IA classes bill a 128 KB minimum per object — millions of tiny objects in IA is a bad idea.
- **Lifecycle transition requests cost money** per 1,000 objects. Transitioning millions of tiny objects can cost more than the savings.
- **EBS is billed on provisioned size, not used.** A 1 TB volume holding 10 GB bills for 1 TB.
- **Snapshots are incremental** — you only pay for changed blocks, not full copies.
- **Intelligent-Tiering** has a small monitoring fee per object but no retrieval fees. "Unpredictable or unknown access patterns" → Intelligent-Tiering, essentially every time.

---

## 5. Cost management tools

| Tool | What it does | The tell |
|---|---|---|
| **Cost Explorer** | Visualize and analyze past cost/usage, forecast up to 12 months, get RI/SP recommendations | "visualize," "analyze trends," "which service is driving cost" |
| **AWS Budgets** | Set cost, usage, RI/SP utilization or coverage budgets; alert on threshold or forecast; **budget actions** can apply an IAM policy or stop instances | "alert me when," "notify before we exceed," "prevent overspending" |
| **Cost and Usage Report (CUR)** | The most granular data available — hourly, resource-level, delivered to S3, queried with Athena/Redshift/QuickSight | "detailed," "resource-level," "custom analysis," "chargeback" |
| **Cost Anomaly Detection** | ML-based detection of unusual spend, with alerts | "unexpected spike," "detect unusual spending automatically" |
| **Pricing Calculator** | Estimate cost of an architecture **before** building it | "estimate," "plan," "before migrating" |
| **Compute Optimizer** | Right-sizing recommendations from CloudWatch metrics | "over-provisioned," "which instance type should we use" |
| **Billing Conductor** | Custom billing views and rates for resellers/internal chargeback | Reseller / MSP scenarios |

**The three-way discrimination that gets tested:** Cost Explorer *visualizes*, CUR gives *raw granular detail*, Budgets *alerts and acts*. If the question wants a notification, it's Budgets. If it wants an interactive graph, Cost Explorer. If it wants per-resource line-item data for a custom chargeback model, CUR.

### Cost allocation tags

- **AWS-generated** (`aws:createdBy`) vs. **user-defined** (your own keys)
- **Must be activated in the Billing console** before they appear in cost reports
- Take **up to 24 hours** to show up, and are **not retroactive** — untagged past usage stays untagged
- A **tagging strategy** is the standard answer to "how do we attribute cost to teams/projects"

---

## 6. AWS Organizations & governance

See the [Organizations & SCP diagram](https://lucid.app/lucidchart/badf1ab3-506e-4e5a-896e-3d8661211fc9/edit).

### Structure

**Root** → **Organizational Units (OUs)** → **Accounts**. OUs can nest. One **management account** owns billing and pays for all members.

### Consolidated billing — two benefits worth memorizing

1. **One bill** across all accounts
2. **Aggregated usage** — volume discount tiers are calculated across the whole organization, so you reach cheaper tiers faster. **Reserved Instances and Savings Plans are shared across accounts by default** (can be disabled per account)

### Service Control Policies

**The single most important fact: an SCP never grants a permission.** It defines the *maximum* available permissions. An identity still needs an IAM policy allowing the action.

- Apply to **every principal in a member account, including that account's root user**
- **Do not apply to the management account** — which is exactly why the management account should hold nothing but billing
- `FullAWSAccess` is attached at the root by default; remove it and everything below is denied
- **Effective permissions = intersection** of every SCP from root downward, then intersected with the account's IAM policies

**SCP vs. IAM policy** is a guaranteed question. SCP = organization-wide guardrail that only restricts. IAM policy = grants permissions to an identity within an account.

### AWS Control Tower

An automated **landing zone** — multi-account setup with best practices pre-applied. Provides:
- **Account Factory** for provisioning new accounts to a standard
- **Guardrails**: **preventive** (implemented as SCPs — stop the action) and **detective** (implemented as AWS Config rules — flag the violation)
- A dashboard for compliance status

"Set up a secure multi-account environment quickly, following best practices" → **Control Tower**, not hand-built Organizations.

---

## 7. Trusted Advisor `[CCP]`

Five check categories: **Cost Optimization · Performance · Security · Fault Tolerance · Service Limits**.

**The catch that gets tested:** Basic and Developer support plans get only a **core subset** of checks (service limits and a handful of security checks). **Business, Enterprise On-Ramp, and Enterprise get the full set.** So "we want Trusted Advisor's cost optimization recommendations" implies at least a Business plan.

Don't confuse it with **Compute Optimizer** (deep right-sizing from actual metrics) or the **Well-Architected Tool** (structured self-review against the six pillars).

---

## 8. Support plans `[CCP — near-guaranteed]`

| Plan | Who you reach | Response time for critical | Notable inclusions |
|---|---|---|---|
| **Basic** | No technical support | — | Docs, whitepapers, forums, core Trusted Advisor checks, Personal Health Dashboard |
| **Developer** | Cloud Support Associates, **business hours, email only**, 1 contact | System impaired: < 12 hrs | General guidance < 24 hrs |
| **Business** | Cloud Support Engineers, **24/7 phone, email, chat**, unlimited contacts | **Production system down: < 1 hr** | **Full Trusted Advisor**, AWS Support API, third-party software support |
| **Enterprise On-Ramp** | 24/7, **pool of TAMs** | **Business-critical down: < 30 min** | Concierge support, proactive guidance |
| **Enterprise** | 24/7, **designated TAM** | **Business-critical down: < 15 min** | Concierge, Well-Architected reviews, Infrastructure Event Management |

**Memorize the three response times:** Business 1 hr, On-Ramp 30 min, Enterprise 15 min. And **the TAM boundary**: no TAM below Enterprise On-Ramp; a *designated* TAM only at Enterprise.

**Third-party software support** (helping you configure common software on AWS) starts at **Business**.

---

## 9. Discriminators — quick recall

| If the scenario says… | The answer is… |
|---|---|
| Steady workload, may move to Fargate later | **Compute Savings Plan** |
| Steady workload, fixed family, may want to resell | **Standard RI** |
| Fault-tolerant batch processing, minimize cost | **Spot** |
| BYOL with core-based licensing | **Dedicated Host** |
| Guarantee capacity in an AZ for a known event | **Capacity Reservation** (no discount) |
| Alert before we exceed budget | **AWS Budgets** |
| Per-resource data for team chargeback | **CUR** |
| Which service is driving our cost increase | **Cost Explorer** |
| Detect unusual spend automatically | **Cost Anomaly Detection** |
| Estimate cost before migrating | **Pricing Calculator** |
| Prevent any account from using a Region | **SCP** |
| Stand up a compliant multi-account setup fast | **Control Tower** |
| Reduce cost of S3 access from private subnets | **Gateway VPC endpoint** |
| Reduce egress cost for a global audience | **CloudFront** |
| High-traffic instances, minimize transfer cost | **NAT Gateway in each AZ** |
| Unknown or changing S3 access patterns | **Intelligent-Tiering** |
| Attribute cost to teams | **Cost allocation tags** (activated in Billing) |

---

## 10. Scenario drills

---

**Q1.** A company runs EC2 instances in three Availability Zones in private subnets. All instances download large software packages from the internet daily. The architecture currently uses a single NAT Gateway in AZ-A. Which change would most reduce data transfer costs?

- **A.** Replace the NAT Gateway with a NAT instance
- **B.** Deploy a NAT Gateway in each of the three Availability Zones and update each private subnet's route table
- **C.** Move all instances into AZ-A
- **D.** Route the traffic through an internet gateway attached to the private subnets

<details><summary>Answer</summary>

**B.** Instances in AZ-B and AZ-C currently pay cross-AZ transfer charges (in both directions) just to reach the NAT Gateway, on top of NAT processing. A NAT Gateway per AZ keeps that traffic local and eliminates the cross-AZ charge. It also removes the single-AZ failure point.

- **A** — a NAT instance may reduce the hourly charge but does nothing about cross-AZ transfer, which is the actual cost driver here. It also adds management burden and a bandwidth ceiling.
- **C** — consolidating into one AZ destroys the availability design to save transfer cost. The exam never rewards this trade.
- **D** — attaching an IGW route to a private subnet makes it a public subnet by definition, exposing the instances. Also, instances without public IPs still couldn't reach the internet.

**Pattern:** cross-AZ charges apply in *both* directions and are invisible until you look for them.
</details>

---

**Q2.** A company commits to a consistent level of compute usage but is actively migrating some workloads from EC2 to AWS Fargate over the next year. Which purchasing option provides savings while accommodating this shift?

- **A.** Standard Reserved Instances for the current EC2 instance family
- **B.** EC2 Instance Savings Plan
- **C.** Compute Savings Plan
- **D.** Spot Instances

<details><summary>Answer</summary>

**C.** A Compute Savings Plan applies across instance families, Regions, operating systems, and tenancies — **and covers Fargate and Lambda**. The commitment follows the workload as it migrates.

- **A** — Standard RIs are locked to an instance family and don't cover Fargate at all. The commitment would strand as workloads move.
- **B** — an EC2 Instance Savings Plan gives a bigger discount but is locked to one family in one Region and, like RIs, doesn't cover Fargate.
- **D** — Spot addresses interruption-tolerant workloads, not steady committed usage, and offers no commitment-based savings structure.

**Pattern:** "Fargate" or "Lambda" in a savings question eliminates every RI and the EC2 Instance Savings Plan immediately.
</details>

---

**Q3.** An organization uses AWS Organizations. An SCP attached to the Production OU denies `ec2:TerminateInstances`. A user in a Production account has an IAM policy granting `ec2:*`. What is the effective permission?

- **A.** The user can terminate instances because IAM policies take precedence
- **B.** The user cannot terminate instances
- **C.** The user can terminate instances only from the AWS Management Console
- **D.** The SCP has no effect because the user is not the root user

<details><summary>Answer</summary>

**B.** Effective permissions are the intersection of the SCP ceiling and the IAM grant. An explicit `Deny` in the SCP cannot be overridden by any IAM policy.

- **A** — inverts the model. SCPs constrain IAM, not the other way around.
- **C** — the access method is irrelevant; SCPs apply to API calls regardless of origin.
- **D** — backwards. SCPs apply to *all* principals in a member account, and notably that **includes** the root user.

**Pattern:** this is the Module 1 evaluation logic applied at organization scale. Same rule, bigger blast radius.
</details>

---

**Q4.** A finance team needs to allocate AWS costs to individual project teams and receive an email when any team's monthly spend exceeds a threshold. Which combination should be used?

- **A.** Cost Explorer and Trusted Advisor
- **B.** Cost allocation tags and AWS Budgets
- **C.** Cost and Usage Report and the Pricing Calculator
- **D.** Compute Optimizer and Cost Anomaly Detection

<details><summary>Answer</summary>

**B.** Cost allocation tags attribute spend to projects; Budgets sets per-tag thresholds and sends notifications.

- **A** — Cost Explorer visualizes but doesn't alert. Trusted Advisor gives general optimization checks, not per-team attribution.
- **C** — CUR provides the raw data but doesn't notify; the Pricing Calculator estimates *future* architectures, not current spend.
- **D** — Compute Optimizer is right-sizing. Anomaly Detection catches *unusual* spend, which isn't the same as a fixed threshold.

**Pattern:** "notify / alert / exceed a threshold" is Budgets, essentially always.
</details>

---

**Q5.** A company needs 24/7 phone access to support engineers, a response time of under one hour for production outages, and access to the full set of Trusted Advisor checks. What is the minimum support plan?

- **A.** Developer
- **B.** Business
- **C.** Enterprise On-Ramp
- **D.** Enterprise

<details><summary>Answer</summary>

**B.** Business is the entry point for 24/7 phone/chat access, a < 1 hour production-down response, and the complete Trusted Advisor check set.

- **A** — Developer is business-hours email only, one contact, and core Trusted Advisor checks only.
- **C** and **D** — both satisfy the requirements, but the question asks for the **minimum**. Over-provisioning support is the trap here; read for "minimum" and "least cost."

**Pattern:** support-plan questions almost always say "minimum" or "most cost-effective." The answer is the *cheapest plan that clears every stated bar*, not the best plan.
</details>

---

**Q6.** EC2 instances in private subnets retrieve several terabytes per month from an S3 bucket in the same Region. Traffic currently routes through a NAT Gateway. What is the most cost-effective change?

- **A.** Create a gateway VPC endpoint for S3 and route S3 traffic through it
- **B.** Create an interface VPC endpoint for S3
- **C.** Move the instances to public subnets with Elastic IPs
- **D.** Enable S3 Transfer Acceleration

<details><summary>Answer</summary>

**A.** A gateway endpoint for S3 has **no hourly charge and no per-GB charge**, and removes NAT processing fees entirely for that traffic.

- **B** — an interface endpoint works, but bills hourly per AZ *plus* per GB. Correct outcome, wrong cost profile — this is the strongest distractor.
- **C** — public subnets with EIPs means traffic uses public addressing and gets charged, plus it exposes the instances. Worse on both axes.
- **D** — Transfer Acceleration speeds *long-distance* uploads over the internet and **adds** cost. Irrelevant to same-Region access.

**Pattern:** gateway endpoints (S3 and DynamoDB only) are free; interface endpoints are not. That's the whole question.
</details>

---

**Q7.** A media company stores 500 TB of video archives. Objects are almost never accessed, but when a legal request arrives, files must be retrievable within 12 hours. Which storage class is most cost-effective?

- **A.** S3 Standard-IA
- **B.** S3 Glacier Instant Retrieval
- **C.** S3 Glacier Flexible Retrieval
- **D.** S3 Glacier Deep Archive

<details><summary>Answer</summary>

**C.** Glacier Flexible Retrieval offers standard retrieval in 3–5 hours and bulk in 5–12 hours, comfortably inside the 12-hour window at a much lower storage price than IA.

- **A** — Standard-IA is priced for milliseconds-access data. Paying that premium for archives accessed almost never wastes money.
- **B** — Glacier Instant Retrieval provides millisecond access at a higher storage cost than Flexible. You'd be paying for speed the requirement doesn't ask for.
- **D** — Deep Archive is cheapest, but standard retrieval takes up to 12 hours and bulk up to 48. It's too tight against a hard 12-hour SLA, and bulk would breach it.

**Pattern:** match the retrieval *time* to the stated SLA, then pick the cheapest class that clears it. Both "too fast" and "too slow" are wrong answers.
</details>

---

**Q8.** A large enterprise is creating dozens of new AWS accounts and wants them provisioned consistently with security guardrails, centralized logging, and a compliance dashboard, with minimal manual setup. What should be recommended?

- **A.** Write CloudFormation StackSets and run them manually per account
- **B.** Use AWS Control Tower
- **C.** Use AWS Config in each account individually
- **D.** Create IAM roles in each account and share credentials with the platform team

<details><summary>Answer</summary>

**B.** Control Tower builds a landing zone: Account Factory for standardized provisioning, preventive guardrails (SCPs) and detective guardrails (Config rules), centralized logging, and a compliance dashboard.

- **A** — StackSets are a *component* of what Control Tower automates. Doing it manually is exactly the burden the question asks to remove.
- **C** — Config detects drift but doesn't provision accounts or apply preventive controls.
- **D** — sharing credentials violates least privilege and solves none of the stated requirements.

**Pattern:** "multi-account," "landing zone," "guardrails," "consistent provisioning" → Control Tower.
</details>

---

## 11. Before you move on — self-check

- [ ] Name three data transfer paths that are free and three that are charged
- [ ] Why is one NAT Gateway per AZ *cheaper* than one shared across AZs?
- [ ] RI vs. Savings Plan — what does each actually commit you to?
- [ ] Which Savings Plan covers Fargate and Lambda?
- [ ] What can an SCP never do?
- [ ] Do SCPs apply to the management account? To a member account's root user?
- [ ] Cost Explorer vs. CUR vs. Budgets — one sentence each
- [ ] At which support plan do you get full Trusted Advisor? A designated TAM?
- [ ] Name three hidden costs in S3 storage classes

---

**Next:** Module 2 — Networking (VPC, endpoints, hybrid connectivity, Route 53). Your largest single block, and it'll now be partly review since you've already seen the cost side of NAT gateways and endpoints.
