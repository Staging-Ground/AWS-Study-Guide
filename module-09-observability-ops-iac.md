# Module 9 — Observability, Ops & IaC

**Covers:** `[BOTH]` · **Est. time:** 3–4 hrs
**Diagrams:**
- [Observability & Audit Signal Map](https://lucid.app/lucidchart/3914829a-89d8-4d81-93b9-9bd49057698a/edit)
- [Deployment Strategies Compared](https://lucid.app/lucidchart/fb9e19d9-4271-46a2-bcc6-04be232877ac/edit)

> **Your fastest module.** Most of this maps onto tooling you already run. The value here is vocabulary translation plus a handful of AWS-specific gotchas.

---

## 1. The four questions

| Question | Service |
|---|---|
| How is it **performing**? | **CloudWatch** |
| **Who** did what? | **CloudTrail** |
| What is the **configuration**? | **AWS Config** |
| **Where** is the request spending time? | **X-Ray** |

Nearly every observability question is really asking which of these four you're being asked. Match the question, and the service follows.

---

## 2. CloudWatch

### Metrics

- Organized by **namespace** (e.g. `AWS/EC2`) with **dimensions** (e.g. `InstanceId`).
- **EC2 basic monitoring is every 5 minutes.** **Detailed monitoring is every 1 minute** and costs extra.
- **High-resolution custom metrics** go down to 1 second.
- Retention is tiered — sub-minute data is kept briefly, 1-minute data for 15 days, 5-minute for 63 days, 1-hour for 15 months.

**The gotcha that matters most:** **memory usage and disk space are not default EC2 metrics.** The hypervisor can see CPU, network, and disk I/O, but it cannot see inside the guest OS. Collecting memory or disk utilization requires the **CloudWatch agent**. This appears constantly, often phrased as "we need to alarm on memory usage."

### Logs

- **Log groups** and **log streams**, with configurable retention (default is never expire — a real cost issue).
- **Metric filters** turn a log pattern into a metric you can alarm on. "Alarm when `ERROR` appears more than 10 times in 5 minutes" → metric filter + alarm.
- **Subscription filters** stream logs in near real time to Kinesis, Firehose, or Lambda.
- **Logs Insights** — a query language for ad hoc log analysis.
- Agents required for on-instance logs; Lambda, API Gateway, and most managed services write natively.

### Alarms

- States: **OK**, **ALARM**, **INSUFFICIENT_DATA**
- Actions: notify SNS, trigger an ASG scaling policy, or **stop / terminate / reboot / recover** an EC2 instance
- **Composite alarms** combine multiple alarms to reduce noise
- **EC2 auto recovery** — an alarm on a failed system status check that recovers the instance on new hardware, keeping the same instance ID, private IP, and EBS volumes

---

## 3. CloudTrail

An audit log of **API calls**: identity, action, timestamp, source IP.

- **Management events** — control-plane operations. **Logged by default.**
- **Data events** — object- and record-level operations (S3 `GetObject`, Lambda `Invoke`). **High volume, cost extra, OFF by default.** A favorite exam detail: "we need to know who read a specific S3 object" requires enabling **data events**.
- **Event History** gives the last **90 days** of management events free in the console. Longer retention requires creating a **trail** that delivers to S3.
- **Organization trails** capture every account in an Organization centrally.
- **Log file validation** produces digest files proving the logs weren't tampered with — the answer for "prove the audit log is intact."
- CloudTrail can stream to **CloudWatch Logs** so you can alarm on specific API activity.

---

## 4. AWS Config

Records **resource configuration over time**.

- Answers what a resource looks like now, what it looked like previously, and what changed.
- **Config rules** evaluate compliance — AWS managed rules or custom Lambda — and support **auto-remediation** via SSM Automation documents.
- **Conformance packs** bundle rules into a compliance framework.
- **Aggregators** roll up compliance across accounts and Regions.

**CloudTrail vs. Config, stated once more because the exam tests it repeatedly:** CloudTrail tells you **who made a change**. Config tells you **what the configuration is and whether it complies**. "Who opened port 22?" is CloudTrail. "Which security groups currently allow 0.0.0.0/0 on port 22?" is Config.

---

## 5. X-Ray

Distributed tracing across services. Follows one request through API Gateway → Lambda → ECS → DynamoDB, showing where latency accumulates and which dependency failed. Produces a service map.

**The tell:** any question about latency or errors in a **multi-service call chain** where you know something is slow but not **which hop**. CloudWatch measures each component in isolation; X-Ray connects them into a single request timeline.

---

## 6. Systems Manager

A large service; know the capabilities by name.

| Capability | What it does | Tell |
|---|---|---|
| **Session Manager** | Shell access with **no open ports, no SSH keys, no bastion**, fully logged | "secure access without a bastion" |
| **Patch Manager** | Automated patching with baselines and maintenance windows | "automate OS patching across the fleet" |
| **Run Command** | Execute commands across many instances without SSH | "run a script on 500 instances" |
| **Parameter Store** | Config and secrets, free standard tier | "store configuration values cheaply" |
| **Automation** | Runbooks for common maintenance, used by Config remediation | "automated remediation" |
| **State Manager** | Keeps instances in a defined state | "ensure the agent stays installed" |
| **Inventory** | Collects installed software and configuration | "what's installed across our fleet" |
| **Fleet Manager** | Manage instances without logging in | — |

All of it requires the **SSM Agent** (pre-installed on Amazon Linux and recent Windows AMIs) plus an **IAM instance profile** granting SSM permissions. "Session Manager isn't working" → missing instance profile or agent, or no route to the SSM endpoints (needs internet, NAT, or VPC interface endpoints).

---

## 7. Infrastructure as Code

### CloudFormation

- **Template** (YAML/JSON) → **stack** (the deployed resources)
- **Change sets** preview what a modification will do before executing it
- **Drift detection** identifies resources changed outside CloudFormation
- **Nested stacks** for reuse; **cross-stack references** via `Outputs` and `Fn::ImportValue`
- **StackSets** deploy the same stack across **multiple accounts and Regions** in one operation
- **`DeletionPolicy: Retain`** preserves a resource when the stack is deleted — the answer for "don't delete the database when we tear down the stack"
- **Stack policies** protect specific resources from updates
- **Rollback on failure** is the default behavior
- Template sections: `Parameters`, `Mappings`, `Conditions`, `Resources` (the only required one), `Outputs`
- Intrinsic functions: `!Ref`, `!GetAtt`, `!Sub`, `!FindInMap`, `!ImportValue`

### The rest of the IaC family

- **CDK** — define infrastructure in TypeScript, Python, Java, etc.; synthesizes to CloudFormation. "Use a familiar programming language."
- **SAM** — a CloudFormation extension with shorthand for serverless resources, plus local testing.
- **Service Catalog** — curated, pre-approved products end users can launch within guardrails. "Let teams self-service from an approved set."
- **Elastic Beanstalk** — platform-level abstraction; it *generates* CloudFormation underneath.

**Beanstalk vs. CloudFormation vs. Service Catalog:** Beanstalk deploys *an application* with sensible defaults. CloudFormation deploys *any infrastructure* declaratively. Service Catalog governs *what others are allowed to deploy*.

---

## 8. Deployment strategies

| Strategy | Downtime | Rollback | Extra capacity | Use for |
|---|---|---|---|---|
| **All at once** | **Yes** | Slow (redeploy) | None | Dev/test only |
| **Rolling** | None | Slow | None (**capacity drops**) | Tolerant of reduced capacity |
| **Rolling with additional batch** | None | Slow | One batch | Production, full capacity required |
| **Immutable** | None | **Fast** (terminate new ASG) | Double, briefly | Safe production deployments |
| **Blue/Green** | None | **Fastest** (switch back) | Two full environments | Instant rollback required |
| **Canary / Linear** | None | Fast, limited blast radius | Small | Gradual, metric-gated rollout |

**Signal phrases:**
- "instant rollback" / "switch back immediately" → **Blue/Green**
- "never operate below full capacity" → **rolling with additional batch** or **immutable**
- "expose to a small percentage first" → **canary**
- "lowest cost, brief downtime acceptable" → **all at once** (non-production only)

Blue/green cutover is implemented with a **Route 53 record change**, an **ALB target group swap**, or a **Beanstalk CNAME swap**. Canary uses **weighted routing** (Route 53 or ALB), **CodeDeploy**, or **Lambda alias traffic shifting**.

---

## 9. The developer tools

- **CodeCommit** — managed Git (note: no longer offered to new customers; CodePipeline integrates with GitHub and others)
- **CodeBuild** — managed build and test
- **CodeDeploy** — deploys to EC2, on-premises, Lambda, and ECS, with in-place and blue/green modes
- **CodePipeline** — orchestrates the stages
- **CodeArtifact** — artifact repository
- **AWS Health Dashboard** — service health plus **personalized events affecting your account**. "Notify us when AWS schedules maintenance on our instances" → Health Dashboard events via EventBridge.

**Your leverage:** CodePipeline ≈ Jenkins pipeline, CodeBuild ≈ a build agent, CodeDeploy ≈ the deploy stage, CloudFormation ≈ Kustomize/Helm in role. Blue/green and canary are the same concepts you use on OpenShift. The genuine differences worth noting: CloudFormation has **no templating language** in the Helm sense (you use `Parameters`, `Mappings`, and `Conditions`, or move to CDK), and rollback is automatic rather than a separate command.

---

## 10. Discriminators — quick recall

| If the scenario says… | The answer is… |
|---|---|
| Alarm on memory or disk usage | **CloudWatch agent** (not a default metric) |
| Alarm when a log pattern appears | **Metric filter + alarm** |
| Stream logs in near real time | **Subscription filter** |
| Recover a failed instance on new hardware | **CloudWatch EC2 auto recovery** |
| Who called this API? | **CloudTrail** |
| Who read a specific S3 object? | **CloudTrail data events** (off by default) |
| Prove logs weren't tampered with | **Log file validation** |
| Audit across all accounts centrally | **Organization trail** |
| Which resources are non-compliant now? | **AWS Config** |
| Automatically fix non-compliant resources | **Config rule + SSM Automation remediation** |
| Which hop in the microservice chain is slow? | **X-Ray** |
| Shell access with no bastion or keys | **Session Manager** |
| Patch the fleet on a schedule | **Patch Manager** |
| Run a script across hundreds of instances | **Run Command** |
| Deploy the same stack to many accounts/Regions | **CloudFormation StackSets** |
| Preview changes before applying | **Change set** |
| Keep the database when deleting the stack | **`DeletionPolicy: Retain`** |
| Detect manual changes to stack resources | **Drift detection** |
| Define infrastructure in Python or TypeScript | **AWS CDK** |
| Let teams self-service approved architectures | **Service Catalog** |
| Notify us of scheduled AWS maintenance | **AWS Health Dashboard + EventBridge** |

---

## 11. Scenario drills

---

**Q1.** An operations team wants a CloudWatch alarm on EC2 memory utilization. The metric is not available in CloudWatch. Why, and what is the fix?

- **A.** Enable detailed monitoring on the instances
- **B.** Install and configure the CloudWatch agent
- **C.** Enable CloudTrail data events
- **D.** Create a custom Config rule

<details><summary>Answer</summary>

**B.** Memory (and disk space) live inside the guest operating system. The hypervisor can't observe them, so they aren't published as default EC2 metrics. The CloudWatch agent runs on the instance and publishes them as custom metrics.

- **A** — detailed monitoring changes the *frequency* of existing metrics from 5 minutes to 1 minute. It doesn't add new ones.
- **C** — CloudTrail data events record API activity on data resources. Unrelated to instance memory.
- **D** — Config evaluates configuration compliance, not runtime resource utilization.

**Pattern:** memory and disk space are the two classic "not a default metric" items. If a question asks for either, the answer involves the agent.
</details>

---

**Q2.** A company must determine which IAM principal read a specific object from an S3 bucket. CloudTrail is enabled with default settings, but the event does not appear. What is the cause?

- **A.** CloudTrail only retains events for 90 days
- **B.** S3 object-level activity is a data event, which is not logged by default
- **C.** The trail is not an organization trail
- **D.** Log file validation is disabled

<details><summary>Answer</summary>

**B.** `GetObject` is a **data event**. Data events are high volume, cost extra, and are disabled by default — they must be explicitly enabled on the trail for the bucket in question.

- **A** — the 90-day limit applies to free Event History. Even so, a recent read would still be missing because data events aren't captured at all by default.
- **C** — organization trails determine *which accounts* are covered, not which event types.
- **D** — log file validation proves integrity. It has no effect on what gets logged.

**Pattern:** management events are on by default; data events are not. That single asymmetry is the whole question.
</details>

---

**Q3.** A company needs to deploy identical VPC and IAM baselines to 30 AWS accounts across 3 Regions, from a central account. What should be used?

- **A.** CloudFormation nested stacks
- **B.** CloudFormation StackSets
- **C.** Deploy the template manually in each account
- **D.** Elastic Beanstalk

<details><summary>Answer</summary>

**B.** StackSets deploy a single template across many accounts and Regions from an administrator account, with automatic deployment to new accounts added to an OU.

- **A** — nested stacks modularize a template *within* one stack in one account. They don't cross account boundaries.
- **C** — 90 manual deployments is exactly the operational burden the question is asking to eliminate, and it drifts immediately.
- **D** — Beanstalk deploys applications, not account baselines.

**Pattern:** "multiple accounts **and** Regions" is StackSets. Nested stacks are the distractor for people who only register "CloudFormation."
</details>

---

**Q4.** A team must be able to roll back a production deployment instantly if problems appear, and wants to test the new version in a production-equivalent environment before any customer traffic reaches it. Which strategy fits?

- **A.** Rolling
- **B.** All at once
- **C.** Blue/green
- **D.** Rolling with an additional batch

<details><summary>Answer</summary>

**C.** Blue/green stands up a complete second environment that can be tested before cutover, and rollback is simply switching traffic back — the fastest rollback available.

- **A** — rolling updates instances in place. There's no separate environment to test, and rollback means rolling the old version back through in batches.
- **B** — all at once causes downtime and has the slowest rollback of all.
- **D** — this maintains capacity during a rolling update, but still updates in place with no pre-cutover test environment and no instant rollback.

**Pattern:** "instant rollback" plus "test before traffic" is blue/green's exact value proposition. Immutable is the closest alternative and would also be defensible if the question dropped the testing requirement.
</details>

---

**Q5.** An application composed of API Gateway, three Lambda functions, and DynamoDB is intermittently slow. CloudWatch shows elevated overall latency but not where it originates. What should be implemented?

- **A.** Enable detailed monitoring
- **B.** Enable AWS X-Ray tracing
- **C.** Create a CloudWatch composite alarm
- **D.** Enable CloudTrail data events

<details><summary>Answer</summary>

**B.** X-Ray traces a request across every service it touches, producing a timeline and service map that show exactly which segment is consuming the time.

- **A** — detailed monitoring increases metric frequency but still reports per-component metrics, not the end-to-end path of a single request.
- **C** — composite alarms combine existing alarms to reduce noise. They add no new visibility.
- **D** — data events record API activity for auditing, not latency breakdown.

**Pattern:** "multiple services" plus "don't know which one is slow" is X-Ray. If it were a single component, CloudWatch would suffice.
</details>

---

**Q6.** A security policy requires that engineers access production EC2 instances without any inbound ports open, without SSH key distribution, and with all session activity logged. What should be used?

- **A.** A bastion host with security group restrictions
- **B.** Systems Manager Session Manager
- **C.** EC2 Instance Connect
- **D.** A VPN with SSH key rotation

<details><summary>Answer</summary>

**B.** Session Manager works through an outbound connection from the SSM agent, so nothing inbound is open, no keys exist, and sessions are logged to CloudTrail and optionally CloudWatch Logs or S3.

- **A** — a bastion requires an open inbound port and SSH keys, failing two of the three requirements.
- **C** — Instance Connect still requires inbound SSH on port 22.
- **D** — a VPN provides network reach but doesn't eliminate keys or open ports on the instance.

**Pattern:** the three-part requirement (no ports, no keys, logged) is Session Manager's exact pitch. This also appeared in Module 8 — it sits at the intersection of security and operations.
</details>

---

**Q7.** A CloudFormation stack includes an RDS database. When the stack is deleted for a test environment teardown, the database must be preserved. What should be configured?

- **A.** A stack policy denying deletion
- **B.** `DeletionPolicy: Retain` on the RDS resource
- **C.** Enable termination protection on the stack
- **D.** Take a manual snapshot before deletion

<details><summary>Answer</summary>

**B.** `DeletionPolicy: Retain` instructs CloudFormation to leave that resource in place when the stack is deleted. (`Snapshot` is another valid value, preserving a snapshot rather than the instance.)

- **A** — stack policies protect resources from **updates**, not from stack deletion.
- **C** — termination protection blocks deleting the **entire stack**, which prevents the intended teardown altogether.
- **D** — a manual snapshot preserves the data but not the running database, and depends on someone remembering to do it.

**Pattern:** `DeletionPolicy` governs deletion behavior; stack policies govern update behavior; termination protection governs the whole stack. Three different scopes, all offered together.
</details>

---

**Q8.** A compliance team must be able to prove that CloudTrail logs have not been modified or deleted since they were written. What should be enabled?

- **A.** S3 versioning on the log bucket
- **B.** CloudTrail log file validation
- **C.** AWS Config recording
- **D.** S3 server access logging

<details><summary>Answer</summary>

**B.** Log file validation produces signed digest files, letting you cryptographically verify that delivered logs haven't been altered or removed.

- **A** — versioning helps recover from deletion but doesn't prove a file's contents are unaltered.
- **C** — Config records resource configuration, unrelated to log integrity.
- **D** — access logging records who accessed the bucket; it doesn't validate file contents.

**Pattern:** "prove logs are intact / tamper-evident" is log file validation. Pair it with S3 Object Lock if the question also demands immutability.
</details>

---

## 12. Before you move on — self-check

- [ ] Which two common metrics require the CloudWatch agent, and why?
- [ ] Basic vs. detailed monitoring — what actually changes?
- [ ] Management events vs. data events — which is on by default?
- [ ] How long is CloudTrail Event History free, and how do you keep logs longer?
- [ ] CloudTrail vs. Config — one question each answers
- [ ] When does a scenario call for X-Ray rather than CloudWatch?
- [ ] Name five Systems Manager capabilities
- [ ] What two things must be in place for Session Manager to work?
- [ ] StackSets vs. nested stacks
- [ ] `DeletionPolicy` vs. stack policy vs. termination protection
- [ ] Name the six deployment strategies and the signal phrase for each
- [ ] Which strategy gives the fastest rollback, and what does it cost?

---

**Next:** Module 11 — Migration & Data Transfer, then Module 12 — the capstone reference architectures and mixed drills.
