# Module 10 — Cost, Billing & Governance

**Covers:** `[SAA moderate]` · **CloudOps selected cost optimization only** · **Est. time:** 5–6 hrs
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

1. **One NAT Gateway serving multiple AZs.** A shared gateway has fewer hourly charges, but traffic from other AZs can add cross-AZ transfer charges and makes internet egress depend on the gateway's AZ. A NAT Gateway per AZ adds hourly charges while keeping each AZ's traffic local and improving AZ resilience. **There is no universally cheapest layout:** compare the extra gateway-hour cost with cross-AZ transfer charges for the actual traffic volume, and honor the availability requirement.

   As a mental model, compare: shared gateway hours + NAT processing + cross-AZ transfer + internet egress versus per-AZ gateway hours + NAT processing + internet egress. The transfer and processing charges still apply to per-AZ gateways; only the cross-AZ portion for traffic routed locally is avoided.

   **Regional NAT gateways (November 2025):** a NAT gateway in *regional* availability mode spans the AZs where the VPC has subnets, so you no longer manage one gateway per AZ by hand. Hourly and per-GB processing charges still apply (check current VPC pricing for how regional mode is metered), and while it expands into a new AZ (up to 60 minutes) traffic from that AZ is processed in another one. SAA-C03 questions written before the feature assume zonal NAT gateways.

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
- **Minimum object size.** Standard-IA, One Zone-IA and Glacier Instant Retrieval bill a 128 KB minimum per object, so millions of tiny objects in IA cost *more*. Glacier Flexible Retrieval and Deep Archive add about 40 KB of overhead per object instead.
- **Lifecycle transition requests cost money** per 1,000 objects. Transitioning millions of tiny objects can cost more than the savings.
- **EBS is billed on provisioned size, not used.** A 1 TB volume holding 10 GB bills for 1 TB.
- **Snapshots are incremental** — you only pay for changed blocks, not full copies.
- **Intelligent-Tiering** charges a small monitoring fee per object of 128 KB or more, and no retrieval fees. Smaller objects are not charged the fee but never leave the frequent tier. "Unpredictable or unknown access patterns" → Intelligent-Tiering, essentially every time.

**Module 4 §5 works through all of this with numbers**: the 128 KB minimum, archive overhead, retrieval break-even points, the silent costs (incomplete multipart uploads, noncurrent versions, delete markers) and a pre-lifecycle checklist.

---

## 5. Cost management tools

| Tool | What it does | The tell |
|---|---|---|
| **Cost Explorer** | Visualize and analyze past cost/usage, forecast up to 12 months, get RI/SP recommendations | "visualize," "analyze trends," "which service is driving cost" |
| **AWS Budgets** | Set cost, usage, RI/SP utilization or coverage budgets; alert on threshold or forecast; **budget actions** can apply an IAM policy or stop instances | "alert me when," "notify before we exceed," "prevent overspending" |
| **Cost and Usage Report (CUR)** | The most granular data available — hourly, resource-level, delivered to S3, queried with Athena/Redshift/AWS Quick (Quick Sight) | "detailed," "resource-level," "custom analysis," "chargeback" |
| **Cost Anomaly Detection** | ML-based detection of unusual spend, with alerts | "unexpected spike," "detect unusual spending automatically" |
| **Pricing Calculator** | Estimate cost of an architecture **before** building it | "estimate," "plan," "before migrating" |
| **Compute Optimizer** | Right-sizing recommendations from CloudWatch metrics | "over-provisioned," "which instance type should we use" |
| **Billing Conductor** | Custom billing views and rates for resellers/internal chargeback | Reseller / MSP scenarios |

**The three-way discrimination that gets tested:** Cost Explorer *visualizes*, CUR gives *raw granular detail*, Budgets *alerts and acts*. If the question wants a notification, it's Budgets. If it wants an interactive graph, Cost Explorer. If it wants per-resource line-item data for a custom chargeback model, CUR.

### Cost allocation tags — summary

- Tags only become billing dimensions after you **activate** them in the Billing console (management account), and they take **up to 24 hours** to appear
- **AWS-generated** tags (`aws:createdBy`) vs. **user-defined** tags, which appear with a `user:` prefix in the CUR
- Activation can be **backfilled up to 12 months**, but only for periods when the tag was actually on the resource
- §6 covers schema design, enforcement, Cost Categories and rollout in depth

---

## 6. Cost allocation tagging in practice

A tag on a resource is free-form metadata. It only becomes useful for cost when it is **activated**, **consistent** and **present on the resources that generate the spend**. Most tagging programs fail on one of those three, not on the choice of keys.

### 6.1 Activation and backfill

- Tagging a resource does nothing for billing until someone **activates that key as a cost allocation tag** in the Billing console, from the **management account** for the whole organization. Teams commonly tag diligently for months, then discover nothing shows in Cost Explorer.
- Activated tags appear in Cost Explorer, Budgets and the CUR within **up to 24 hours**.
- **Backfill (since March 2024):** the management account can apply a tag's activation retroactively for up to **12 months**, once every 24 hours. Backfill only surfaces periods **when the tag was actually on the resource**. Usage that was never tagged stays unattributed forever. Older material that says tags are "not retroactive" is out of date on the first point and still right on the second.
- AWS-generated tags use the reserved `aws:` prefix (for example, `aws:createdBy`), and you cannot create keys there. Your keys appear as `user:<key>` in the CUR.

### 6.2 Four mechanics that break reports

1. **Tags are case-sensitive.** `Environment=prod`, `environment=Prod` and `Env=production` are three different things in a report. A year of drift produces a cost report that looks precise and means nothing.
2. **Child resources don't inherit tags.** Auto Scaling groups need **`PropagateAtLaunch`** for instances to get the group's tags. EBS volumes created at launch need **tag specifications** in the launch template. Snapshots don't inherit from volumes unless you copy tags. CloudFormation **stack-level tags do propagate** to supported resources, which is a useful lever.
3. **Not everything can be tagged, and some tagged things still produce untagged cost.** Data transfer is the big one: a significant line item that generally cannot be attributed by tag. Support charges, taxes and some shared-service costs are the same. This is why 100% coverage is not a goal.
4. **Untagged history cannot be fixed.** See backfill above. Activate keys early.

### 6.3 Designing the schema

Keep it to **five to eight mandatory keys**. Every additional key is compliance burden that erodes coverage.

| Key | Purpose | Value discipline |
|---|---|---|
| `CostCenter` | Who pays; must match finance's actual codes | Controlled list from finance |
| `Application` | What it belongs to | Controlled list |
| `Environment` | prod / stage / dev / test | Fixed vocabulary, lowercase |
| `Owner` | Who to ask (a distribution list, not a person) | Email format |
| `ManagedBy` | terraform / cdk / cloudformation / manual | Tells you what is safe to change |
| `DataClassification` | Also drives security controls | Fixed vocabulary |

Two rules matter more than the key list: **lowercase values with no spaces**, and a **documented vocabulary agreed with finance before you implement**. If finance's cost centers are four-digit codes, your tag values are four-digit codes, not team nicknames you will have to map later.

Optional keys that pay for themselves: `AutoShutdown=true` for development resources a scheduler can stop overnight, and `ExpirationDate` for temporary environments.

### 6.4 Enforcement, from weakest to strongest

| Mechanism | What it does | Where it fits |
|---|---|---|
| **AWS Config `required-tags` rule** | Detects resources missing required tags after creation | Visibility, plus SSM Automation remediation |
| **Tag policies** (Organizations) | Standardize allowed keys, capitalization and values; report noncompliance; can enforce on specified resource types | Fixes the case-drift problem specifically |
| **SCP or IAM policy with `aws:RequestTag` / `aws:TagKeys`** | Denies resource creation without the required tags | Hard prevention |
| **IaC default tags** | Applies tags at the source, every time | The one that actually works |
| **Service Catalog TagOptions** | Forces tags on products others launch | Self-service with guardrails |

**The distinction the exam tests:** tag policies govern **what tags may look like**; SCPs govern **whether the resource can be created at all**. A tag policy will not stop someone creating an untagged instance.

In practice, **infrastructure as code is the real enforcement point**. Terraform's provider-level `default_tags` and CDK's `Tags.of(scope).add()` tag everything in scope with no human in the loop. It is the same idea as setting common labels at the Kustomize level instead of trusting each manifest. Everything else in the table catches what escapes the pipeline.

### 6.5 Where tagging can't reach

Tags handle two things badly: untaggable costs and shared infrastructure.

- **The account is the strongest cost boundary.** It needs no tagging discipline, and consolidated billing separates it cleanly. The common pattern is accounts for the hard boundaries (prod vs. non-prod, business unit) and tags for finer dimensions inside them.
- **AWS Cost Categories** are the underused piece. They define rules that group accounts, tags, services and charge types into named buckets, a virtual dimension available in Cost Explorer, Budgets and the CUR without changing a single tag. Two things make them valuable:
  - You can **reorganize reporting when the org chart changes** without retagging anything.
  - **Split charge rules** allocate shared costs (the shared-services account, central logging, NAT gateways) to other categories proportionally, evenly or by fixed percentages. This is the standard answer to "how do we fairly charge back shared infrastructure?"

### 6.6 Measuring coverage

- Track coverage as a **percentage of spend, not of resources**. One untagged RDS cluster outweighs a thousand untagged S3 objects. In Cost Explorer, group or filter by the tag and look at the "No tag key" value to size the gap in dollars.
- Target **90–95%**. The remainder is data transfer, support and taxes, and chasing it is wasted effort.
- For real chargeback, use the **CUR**, which carries a column per activated tag. Query it with Athena and visualize it with Quick Sight. Cost Explorer is for exploration; the CUR is for invoicing someone.

### 6.7 Rollout order

The sequence matters more than the content:

1. **Baseline:** how much spend is attributable today?
2. **Agree the vocabulary with finance** before implementing anything.
3. **Activate the keys in Billing immediately**, even before compliance is good. Backfill covers 12 months, but only where tags existed.
4. **Apply tags through IaC** for everything new.
5. **Bulk-tag existing resources** with Tag Editor in Resource Groups.
6. **Detect** with Config rules, and publish coverage by team.
7. **Enforce** with tag policies, then SCPs, only once compliance is already high.
8. **Report** with Cost Categories and per-team budgets, and review monthly.
9. **Retire keys** nobody queries.

The step that bites: **enforcing before people can comply causes outages**. An SCP that denies untagged `RunInstances` will break an automation pipeline nobody remembered.

### 6.8 How the exam frames it

| Scenario language | Answer |
|---|---|
| "Attribute costs to teams or projects" | Cost allocation tags, **activated** in the Billing console |
| "Tags aren't appearing in cost reports" | Not activated, or still within the 24-hour delay |
| "Enforce consistent tag capitalization org-wide" | **Tag policies** |
| "Prevent creation of untagged resources" | **SCP with `aws:RequestTag`** |
| "Identify non-compliant resources" | **Config `required-tags` rule** |
| "Bulk-tag thousands of existing resources" | **Tag Editor** |
| "Group spend into business units across accounts and tags" | **Cost Categories** |
| "Allocate shared service costs fairly" | **Cost Categories split charge rules** |
| "Per-resource detail for chargeback" | **CUR**, not Cost Explorer |

---

## 7. AWS Organizations & governance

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

## 8. Trusted Advisor

Trusted Advisor evaluates AWS environments against best-practice checks, including security, fault tolerance, performance, service limits, and cost optimization. For CloudOps, recognize that security-check findings can prompt remediation; do not treat Trusted Advisor as a replacement for continuous configuration compliance with AWS Config.

Don't confuse it with **Compute Optimizer** (right-sizing recommendations based on utilization) or the **Well-Architected Tool** (a structured review against the Well-Architected Framework). Support-plan entitlements can change, so use current AWS documentation rather than memorizing historical plan tiers.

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
| High cross-AZ traffic plus AZ-resilience requirement | **Compare NAT Gateway per AZ against shared-gateway cross-AZ charges** |
| Unknown or changing S3 access patterns | **Intelligent-Tiering** |
| Attribute cost to teams | **Cost allocation tags** (activated in Billing) |
| Enforce consistent tag keys and capitalization | **Tag policies** |
| Block creation of untagged resources | **SCP with `aws:RequestTag` / `aws:TagKeys`** |
| Tag thousands of existing resources at once | **Tag Editor** |
| Charge back shared infrastructure fairly | **Cost Categories split charge rules** |

---

## 10. Scenario drills

---

**Q1.** A company runs EC2 instances in three Availability Zones in private subnets. All instances download large software packages from the internet daily through one NAT Gateway in AZ-A. Its cost review shows that cross-AZ transfer charges from AZ-B and AZ-C exceed the cost of adding two NAT Gateways. The application must also retain internet egress if one AZ fails. Which change best meets the requirements?

- **A.** Route the traffic through an internet gateway attached to the private subnets
- **B.** Deploy a NAT Gateway in each of the three Availability Zones and update each private subnet's route table
- **C.** Move all instances into AZ-A
- **D.** Replace the NAT Gateway with a NAT instance

<details><summary>Answer</summary>

**B.** Given the stated cost comparison and availability requirement, one NAT Gateway per AZ keeps each AZ's traffic local and removes the single-AZ dependency. This is not a universal cost rule: at lower cross-AZ traffic volumes, the additional hourly charges can make a shared gateway cheaper.

- **A** — attaching an IGW route to a private subnet makes it a public subnet by definition, exposing the instances. Also, instances without public IPs still couldn't reach the internet.
- **C** — consolidating into one AZ destroys the availability design to save transfer cost. The exam never rewards this trade.
- **D** — a NAT instance does not address the cross-AZ path in the stated design and adds management burden and a bandwidth ceiling.

**Pattern:** compare fixed gateway-hour charges with cross-AZ transfer and processing charges; choose the layout that meets the availability requirement at the lowest total cost for the stated traffic.
</details>

---

**Q2.** A company commits to a consistent level of compute usage but is actively migrating some workloads from EC2 to AWS Fargate over the next year. Which purchasing option provides savings while accommodating this shift?

- **A.** Standard Reserved Instances for the current EC2 instance family
- **B.** Spot Instances
- **C.** EC2 Instance Savings Plan
- **D.** Compute Savings Plan

<details><summary>Answer</summary>

**D.** A Compute Savings Plan applies across instance families, Regions, operating systems, and tenancies — **and covers Fargate and Lambda**. The commitment follows the workload as it migrates.

- **A** — Standard RIs are locked to an instance family and don't cover Fargate at all. The commitment would strand as workloads move.
- **B** — Spot addresses interruption-tolerant workloads, not steady committed usage, and offers no commitment-based savings structure.
- **C** — an EC2 Instance Savings Plan gives a bigger discount but is locked to one family in one Region and, like RIs, doesn't cover Fargate.

**Pattern:** "Fargate" or "Lambda" in a savings question eliminates every RI and the EC2 Instance Savings Plan immediately.
</details>

---

**Q3.** An organization uses AWS Organizations. An SCP attached to the Production OU denies `ec2:TerminateInstances`. A user in a Production account has an IAM policy granting `ec2:*`. What is the effective permission?

- **A.** The user cannot terminate instances
- **B.** The SCP has no effect because the user is not the root user
- **C.** The user can terminate instances because IAM policies take precedence
- **D.** The user can terminate instances only from the AWS Management Console

<details><summary>Answer</summary>

**A.** Effective permissions are the intersection of the SCP ceiling and the IAM grant. An explicit `Deny` in the SCP cannot be overridden by any IAM policy.

- **B** — backwards. SCPs apply to *all* principals in a member account, and notably that **includes** the root user.
- **C** — inverts the model. SCPs constrain IAM, not the other way around.
- **D** — the access method is irrelevant; SCPs apply to API calls regardless of origin.

**Pattern:** this is the Module 1 evaluation logic applied at organization scale. Same rule, bigger blast radius.
</details>

---

**Q4.** A finance team needs to allocate AWS costs to individual project teams and receive an email when any team's monthly spend exceeds a threshold. Which combination should be used?

- **A.** Compute Optimizer and Cost Anomaly Detection
- **B.** Cost Explorer and Trusted Advisor
- **C.** Cost allocation tags and AWS Budgets
- **D.** Cost and Usage Report and the Pricing Calculator

<details><summary>Answer</summary>

**C.** Cost allocation tags attribute spend to projects; Budgets sets per-tag thresholds and sends notifications.

- **A** — Compute Optimizer is right-sizing. Anomaly Detection catches *unusual* spend, which isn't the same as a fixed threshold.
- **B** — Cost Explorer visualizes but doesn't alert. Trusted Advisor gives general optimization checks, not per-team attribution.
- **D** — CUR provides the raw data but doesn't notify; the Pricing Calculator estimates *future* architectures, not current spend.

**Pattern:** "notify / alert / exceed a threshold" is Budgets, essentially always.
</details>

---

**Q5.** EC2 instances in private subnets retrieve several terabytes per month from an S3 bucket in the same Region. Traffic currently routes through a NAT Gateway. What is the most cost-effective change?

- **A.** Enable S3 Transfer Acceleration
- **B.** Move the instances to public subnets with Elastic IPs
- **C.** Create an interface VPC endpoint for S3
- **D.** Create a gateway VPC endpoint for S3 and route S3 traffic through it

<details><summary>Answer</summary>

**D.** A gateway endpoint for S3 has **no hourly charge and no per-GB charge**, and removes NAT processing fees entirely for that traffic.

- **A** — Transfer Acceleration speeds *long-distance* uploads over the internet and **adds** cost. Irrelevant to same-Region access.
- **B** — public subnets with EIPs means traffic uses public addressing and gets charged, plus it exposes the instances. Worse on both axes.
- **C** — an interface endpoint works, but bills hourly per AZ *plus* per GB. Correct outcome, wrong cost profile — this is the strongest distractor.

**Pattern:** gateway endpoints (S3 and DynamoDB only) are free; interface endpoints are not. That's the whole question.
</details>

---

**Q6.** A media company stores 500 TB of video archives. Objects are almost never accessed, but when a legal request arrives, files must be retrievable within 12 hours. Which storage class is most cost-effective?

- **A.** S3 Glacier Deep Archive
- **B.** S3 Glacier Instant Retrieval
- **C.** S3 Glacier Flexible Retrieval
- **D.** S3 Standard-IA

<details><summary>Answer</summary>

**C.** Glacier Flexible Retrieval offers standard retrieval in 3–5 hours and bulk in 5–12 hours, comfortably inside the 12-hour window at a much lower storage price than IA.

- **A** — Deep Archive is cheapest, but standard retrieval takes up to 12 hours and bulk up to 48. It's too tight against a hard 12-hour SLA, and bulk would breach it.
- **B** — Glacier Instant Retrieval provides millisecond access at a higher storage cost than Flexible. You'd be paying for speed the requirement doesn't ask for.
- **D** — Standard-IA is priced for milliseconds-access data. Paying that premium for archives accessed almost never wastes money.

**Pattern:** match the retrieval *time* to the stated SLA, then pick the cheapest class that clears it. Both "too fast" and "too slow" are wrong answers.
</details>

---

**Q7.** A large enterprise is creating dozens of new AWS accounts and wants them provisioned consistently with security guardrails, centralized logging, and a compliance dashboard, with minimal manual setup. What should be recommended?

- **A.** Use AWS Control Tower
- **B.** Write CloudFormation StackSets and run them manually per account
- **C.** Create IAM roles in each account and share credentials with the platform team
- **D.** Use AWS Config in each account individually

<details><summary>Answer</summary>

**A.** Control Tower builds a landing zone: Account Factory for standardized provisioning, preventive guardrails (SCPs) and detective guardrails (Config rules), centralized logging, and a compliance dashboard.

- **B** — StackSets are a *component* of what Control Tower automates. Doing it manually is exactly the burden the question asks to remove.
- **C** — sharing credentials violates least privilege and solves none of the stated requirements.
- **D** — Config detects drift but doesn't provision accounts or apply preventive controls.

**Pattern:** "multi-account," "landing zone," "guardrails," "consistent provisioning" → Control Tower.
</details>

---

**Q8.** A company tagged every resource with `Project` six months ago and requires the tag in every pipeline. Finance now opens Cost Explorer and cannot group or filter costs by `Project` at all. What is the most likely cause?

- **A.** The tags were applied with lowercase values, which Cost Explorer ignores
- **B.** The `Project` key was never activated as a cost allocation tag in the management account's Billing console
- **C.** Tags only appear in Cost Explorer after a tag policy is attached to the organization
- **D.** Cost Explorer cannot show user-defined tags; only the CUR can

<details><summary>Answer</summary>

**B.** Tags become billing dimensions only after activation. Activating now shows them within 24 hours, and a backfill can apply the activation to the past 12 months, because the tag was on the resources during that time.

- **A** — Values are case-sensitive, which causes inconsistent groups, but lowercase values are not ignored.
- **C** — Tag policies standardize tags; they are not required for tags to appear in billing.
- **D** — Cost Explorer supports grouping and filtering by activated user-defined tags.

**Pattern:** "tagged but not visible in billing" → not activated (or within the 24-hour delay).
</details>

---

**Q9.** A shared-services account runs central logging, NAT gateways and a CI platform used by five product teams. Finance wants each team's monthly cost report to include a fair share of these shared costs, proportional to each team's own spend, without retagging any resources. What should be used?

- **A.** AWS Cost Categories with a split charge rule that allocates the shared-services cost proportionally across the team categories
- **B.** Moving the shared resources into each team's account
- **C.** A separate AWS Budget for each team that includes the shared-services account
- **D.** A tag policy that requires every shared resource to carry all five team tags

<details><summary>Answer</summary>

**A.** Cost Categories group costs into business dimensions without changing tags. Split charge rules allocate a shared category's cost to other categories proportionally, evenly or by fixed percentages.

- **B** — This duplicates infrastructure and cost just to make reporting easier.
- **C** — Budgets alert on spending; they do not reallocate shared costs into team reports.
- **D** — A resource can hold only one value per tag key, and tags cannot express a proportional split.

**Pattern:** "fairly allocate shared costs" → Cost Categories split charge rules.
</details>

---

## 11. Before you move on — self-check

- [ ] Name three data transfer paths that are free and three that are charged
- [ ] What costs change when using one NAT Gateway per AZ instead of one shared gateway, and how does traffic volume affect the comparison?
- [ ] RI vs. Savings Plan — what does each actually commit you to?
- [ ] Which Savings Plan covers Fargate and Lambda?
- [ ] What can an SCP never do?
- [ ] Do SCPs apply to the management account? To a member account's root user?
- [ ] Cost Explorer vs. CUR vs. Budgets — one sentence each
- [ ] Name three hidden costs in S3 storage classes
- [ ] A team tagged everything months ago, but Cost Explorer shows nothing. Why, and what does backfill recover?
- [ ] Why does `Environment=Prod` vs. `environment=prod` matter, and which control fixes it?
- [ ] Tag policy vs. SCP with `aws:RequestTag` — which stops an untagged instance being launched?
- [ ] Which costs can't be attributed by tags, and what is a realistic coverage target?
- [ ] What do Cost Categories add, and what problem do split charge rules solve?
- [ ] Why measure tag coverage by spend rather than by resource count?

---

**Next:** Module 2 — Networking (VPC, endpoints, hybrid connectivity, Route 53). Your largest single block, and it'll now be partly review since you've already seen the cost side of NAT gateways and endpoints.
