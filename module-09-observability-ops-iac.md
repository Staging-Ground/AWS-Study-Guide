# Module 9 — Observability, Ops & IaC

**Covers:** `[BOTH]` · **CloudOps heavy** · **Est. time:** 3–4 hrs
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

For network and request-path troubleshooting, select logs by layer: **VPC Flow Logs** for accepted/rejected flow metadata; **ELB access logs** for load-balancer requests and target responses; **AWS WAF web ACL logs** for rule matches/actions; **CloudFront logs** for distribution requests and cache behavior; and **container logs** for application/runtime output. Enable the needed source and use its supported delivery destination, permissions, and retention settings; these logs answer different questions and are not interchangeable.

### Alarms

- States: **OK**, **ALARM**, **INSUFFICIENT_DATA**
- Actions: notify SNS, trigger an ASG scaling policy, or **stop / terminate / reboot / recover** an EC2 instance
- **Composite alarms** combine multiple alarms to reduce noise
- **EC2 auto recovery** — an alarm on a failed system status check that recovers the instance on new hardware, keeping the same instance ID, private IP, and EBS volumes

### Dashboards and operational signals

- Use **CloudWatch dashboards** to combine metrics and alarms across workloads; dashboards can be shared across accounts and Regions.
- For EC2 and container hosts, configure the **CloudWatch agent** to collect guest OS metrics and logs. Confirm agent status, permissions, and network access to the relevant endpoints when data is missing.
- For Prometheus-based workloads (common on EKS), **Amazon Managed Service for Prometheus** stores and queries Prometheus metrics without running Prometheus servers, and **Amazon Managed Grafana** provides managed Grafana workspaces that query Managed Prometheus, CloudWatch, X-Ray and other sources, with IAM Identity Center sign-in. "The ops team already uses Grafana dashboards and wants it managed" → Managed Grafana.
- **CloudWatch Container Insights** collects cluster, node, task and pod metrics and logs for ECS and EKS, through the CloudWatch agent or the EKS add-on.
- **AI workloads (Amazon Bedrock):** Bedrock publishes runtime metrics such as invocations, latency, throttles and token counts to CloudWatch. **Model invocation logging** (off by default) records prompts and responses to CloudWatch Logs or S3 for audit and troubleshooting. CloudTrail records the API calls but not the full prompt and response content.
- Route alarm notifications through **SNS**; use **EventBridge** when an event needs filtering, routing, or an automated response.

### Network monitoring

Use the monitor that matches the path, then correlate its measurements with network logs and configuration:

- **CloudWatch Internet Monitor** helps identify availability and performance impacts to users accessing internet-facing applications.
- For hybrid paths, use **CloudWatch metrics for Site-to-Site VPN and Direct Connect**, together with VPC Flow Logs and alarms, to monitor tunnel/connection health and traffic symptoms.
- **VPC Flow Logs** show accepted/rejected flow metadata; **Route 53 Resolver query logs** show DNS requests and responses. Neither captures packet contents.

Alarms and dashboards make degradation visible; they do not by themselves identify a faulty route, security rule, or remote endpoint. Follow the measured path and verify the configuration and logs at each boundary.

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

**CloudOps workflow:** use prebuilt or custom **Automation runbooks** for repeatable operations and remediation. When a runbook fails, inspect its execution history and step output, then verify the target's SSM managed-node status, IAM permissions, agent, and connectivity before rerunning it.

### AI-assisted operational tools in the SOA-C03 objectives

- **AWS DevOps Agent** can investigate incidents across connected operational data, provide root-cause analysis and mitigation recommendations, and surface recurring operational improvements. See [AWS DevOps Agent](https://aws.amazon.com/devops-agent/).
- **Kiro** is an agentic engineering tool that can plan, build, review, and verify engineering work. It can assist an operator's investigation or change workflow; it is not a substitute for CloudWatch evidence, change controls, or a tested remediation runbook. See [Kiro](https://kiro.dev/).

Keep the operational roles distinct: CloudWatch detects and measures; EventBridge routes events; Systems Manager Automation executes approved runbooks; AI-assisted tools can help investigate or prepare changes that an operator verifies.

---

## 7. Infrastructure as Code

### CloudFormation

- **Template** (YAML/JSON) → **stack** (the deployed resources)
- **Change sets** preview what a modification will do before executing it
- **Drift detection** identifies resources changed outside CloudFormation
- **Nested stacks** for reuse; **cross-stack references** via `Outputs` and `Fn::ImportValue`
- **StackSets** deploy the same stack across **multiple accounts and Regions** in one operation. With **service-managed permissions** (through Organizations), the required roles are created for you, and **automatic deployment** adds the stack to accounts that join a target OU later. **Self-managed permissions** require you to create the administration and execution roles in every account yourself.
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

### Sharing instead of duplicating: AWS RAM

SOA-C03 Skill 3.1.4 pairs StackSets with **AWS Resource Access Manager (RAM)**. StackSets **deploy a copy** of resources into many accounts. RAM **shares one resource** so other accounts can use it: subnets (VPC sharing), transit gateways, Route 53 Resolver rules, prefix lists, IPAM pools, License Manager configurations and more. Share with the organization or an OU so new accounts get access automatically. See Module 2 §4 for the networking cases.

### Terraform and Git `[CloudOps]`

SOA-C03 Skill 3.1.6 names Terraform and Git. What to know operationally:

- **Workflow:** `terraform init` → `plan` (review the diff) → `apply`. In a pipeline, apply the reviewed plan file, not a fresh plan.
- **Remote state with locking:** keep state in an **S3 backend** with **state locking** and **bucket versioning**, never on laptops or in Git. State files can contain secrets, and concurrent applies without locking corrupt state.
- **Drift:** `terraform plan` shows differences between the state, the configuration and the real resources. CloudFormation drift detection does not see Terraform-managed resources.
- **Git** is the source of truth for configuration and review (pull requests), and a pipeline (CodePipeline, GitHub Actions) runs the plan and apply with an IAM role, not personal keys.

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

**CloudOps deployment checks:** when a deployment fails, inspect the CloudFormation stack events and the first failed resource, then check the relevant IAM permissions, quotas, subnet address capacity, and resource dependencies. For multi-account/Region rollout, verify StackSet administration/execution roles and target account/Region settings. For Git/Terraform deployments, know the repository/plan/apply workflow and how to identify a failed or drifted deployment.

---

## 10. Operational troubleshooting loop

1. **Scope the symptom:** which resource, Region, AZ, account, and time window are affected?
2. **Observe:** correlate CloudWatch metrics/alarms with logs, CloudTrail changes, health events, and relevant network logs.
3. **Isolate:** test the smallest failing layer (identity, DNS, route, network control, target health, service configuration, or capacity).
4. **Remediate safely:** use the appropriate AWS control or an approved Systems Manager/EventBridge automation; preserve evidence and avoid broad changes.
5. **Verify:** confirm recovery through the original metric, log, health check, or application request, and document the cause.

## 11. Discriminators — quick recall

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

## 12. Scenario drills

---

**Q1.** An operations team wants a CloudWatch alarm on EC2 memory utilization. The metric is not available in CloudWatch. Why, and what is the fix?

- **A.** Create a custom Config rule
- **B.** Enable detailed monitoring on the instances
- **C.** Enable CloudTrail data events
- **D.** Install and configure the CloudWatch agent

<details><summary>Answer</summary>

**D.** Memory (and disk space) live inside the guest operating system. The hypervisor can't observe them, so they aren't published as default EC2 metrics. The CloudWatch agent runs on the instance and publishes them as custom metrics.

- **A** — Config evaluates configuration compliance, not runtime resource utilization.
- **B** — detailed monitoring changes the *frequency* of existing metrics from 5 minutes to 1 minute. It doesn't add new ones.
- **C** — CloudTrail data events record API activity on data resources. Unrelated to instance memory.

**Pattern:** memory and disk space are the two classic "not a default metric" items. If a question asks for either, the answer involves the agent.
</details>

---

**Q2.** A company must determine which IAM principal read a specific object from an S3 bucket. CloudTrail is enabled with default settings, but the event does not appear. What is the cause?

- **A.** S3 object-level activity is a data event, which is not logged by default
- **B.** The trail is not an organization trail
- **C.** CloudTrail only retains events for 90 days
- **D.** Log file validation is disabled

<details><summary>Answer</summary>

**A.** `GetObject` is a **data event**. Data events are high volume, cost extra, and are disabled by default — they must be explicitly enabled on the trail for the bucket in question.

- **B** — organization trails determine *which accounts* are covered, not which event types.
- **C** — the 90-day limit applies to free Event History. Even so, a recent read would still be missing because data events aren't captured at all by default.
- **D** — log file validation proves integrity. It has no effect on what gets logged.

**Pattern:** management events are on by default; data events are not. That single asymmetry is the whole question.
</details>

---

**Q3.** A company needs to deploy identical VPC and IAM baselines to 30 AWS accounts across 3 Regions, from a central account. What should be used?

- **A.** Elastic Beanstalk
- **B.** CloudFormation nested stacks
- **C.** CloudFormation StackSets
- **D.** Deploy the template manually in each account

<details><summary>Answer</summary>

**C.** StackSets deploy a single template across many accounts and Regions from an administrator account, with automatic deployment to new accounts added to an OU.

- **A** — Beanstalk deploys applications, not account baselines.
- **B** — nested stacks modularize a template *within* one stack in one account. They don't cross account boundaries.
- **D** — 90 manual deployments is exactly the operational burden the question is asking to eliminate, and it drifts immediately.

**Pattern:** "multiple accounts **and** Regions" is StackSets. Nested stacks are the distractor for people who only register "CloudFormation."
</details>

---

**Q4.** A team must be able to roll back a production deployment instantly if problems appear, and wants to test the new version in a production-equivalent environment before any customer traffic reaches it. Which strategy fits?

- **A.** Rolling
- **B.** Blue/green
- **C.** All at once
- **D.** Rolling with an additional batch

<details><summary>Answer</summary>

**B.** Blue/green stands up a complete second environment that can be tested before cutover, and rollback is simply switching traffic back — the fastest rollback available.

- **A** — rolling updates instances in place. There's no separate environment to test, and rollback means rolling the old version back through in batches.
- **C** — all at once causes downtime and has the slowest rollback of all.
- **D** — this maintains capacity during a rolling update, but still updates in place with no pre-cutover test environment and no instant rollback.

**Pattern:** "instant rollback" plus "test before traffic" is blue/green's exact value proposition. Immutable is the closest alternative and would also be defensible if the question dropped the testing requirement.
</details>

---

**Q5.** An application composed of API Gateway, three Lambda functions, and DynamoDB is intermittently slow. CloudWatch shows elevated overall latency but not where it originates. What should be implemented?

- **A.** Enable AWS X-Ray tracing
- **B.** Enable CloudTrail data events
- **C.** Enable detailed monitoring
- **D.** Create a CloudWatch composite alarm

<details><summary>Answer</summary>

**A.** X-Ray traces a request across every service it touches, producing a timeline and service map that show exactly which segment is consuming the time.

- **B** — data events record API activity for auditing, not latency breakdown.
- **C** — detailed monitoring increases metric frequency but still reports per-component metrics, not the end-to-end path of a single request.
- **D** — composite alarms combine existing alarms to reduce noise. They add no new visibility.

**Pattern:** "multiple services" plus "don't know which one is slow" is X-Ray. If it were a single component, CloudWatch would suffice.
</details>

---

**Q6.** A security policy requires that engineers access production EC2 instances without any inbound ports open, without SSH key distribution, and with all session activity logged. What should be used?

- **A.** A bastion host with security group restrictions
- **B.** Systems Manager Session Manager
- **C.** A VPN with SSH key rotation
- **D.** EC2 Instance Connect

<details><summary>Answer</summary>

**B.** Session Manager works through an outbound connection from the SSM agent, so nothing inbound is open, no keys exist, and sessions are logged to CloudTrail and optionally CloudWatch Logs or S3.

- **A** — a bastion requires an open inbound port and SSH keys, failing two of the three requirements.
- **C** — a VPN provides network reach but doesn't eliminate keys or open ports on the instance.
- **D** — Instance Connect still requires inbound SSH on port 22.

**Pattern:** the three-part requirement (no ports, no keys, logged) is Session Manager's exact pitch. This also appeared in Module 8 — it sits at the intersection of security and operations.
</details>

---

**Q7.** A CloudFormation stack includes an RDS database. When the stack is deleted for a test environment teardown, the database must be preserved. What should be configured?

- **A.** A stack policy denying deletion
- **B.** Enable termination protection on the stack
- **C.** `DeletionPolicy: Retain` on the RDS resource
- **D.** Take a manual snapshot before deletion

<details><summary>Answer</summary>

**C.** `DeletionPolicy: Retain` instructs CloudFormation to leave that resource in place when the stack is deleted. (`Snapshot` is another valid value, preserving a snapshot rather than the instance.)

- **A** — stack policies protect resources from **updates**, not from stack deletion.
- **B** — termination protection blocks deleting the **entire stack**, which prevents the intended teardown altogether.
- **D** — a manual snapshot preserves the data but not the running database, and depends on someone remembering to do it.

**Pattern:** `DeletionPolicy` governs deletion behavior; stack policies govern update behavior; termination protection governs the whole stack. Three different scopes, all offered together.
</details>

---

**Q8.** A compliance team must be able to prove that CloudTrail logs have not been modified or deleted since they were written. What should be enabled?

- **A.** S3 server access logging
- **B.** AWS Config recording
- **C.** S3 versioning on the log bucket
- **D.** CloudTrail log file validation

<details><summary>Answer</summary>

**D.** Log file validation produces signed digest files, letting you cryptographically verify that delivered logs haven't been altered or removed.

- **A** — access logging records who accessed the bucket; it doesn't validate file contents.
- **B** — Config records resource configuration, unrelated to log integrity.
- **C** — versioning helps recover from deletion but doesn't prove a file's contents are unaltered.

**Pattern:** "prove logs are intact / tamper-evident" is log file validation. Pair it with S3 Object Lock if the question also demands immutability.
</details>

---

**Q9.** One team wants to know when users in particular cities and ISPs see degraded availability or latency for an internet-facing application. Another team must be alerted when a Site-to-Site VPN tunnel to the data center goes down. Which pair of choices fits?

- **A.** X-Ray traces for the user experience; Route 53 health checks on the on-premises router for the tunnel
- **B.** CloudWatch Internet Monitor for the user experience; a CloudWatch alarm on the VPN `TunnelState` metric for the tunnel
- **C.** CloudWatch RUM for the user experience; AWS Health Dashboard events for the tunnel
- **D.** CloudWatch Synthetics canaries from one Region for the user experience; VPC Flow Logs for the tunnel

<details><summary>Answer</summary>

**B.** Internet Monitor uses AWS's view of internet traffic to report availability and performance by city and network for your application's users. Site-to-Site VPN publishes `TunnelState` (and data in/out) metrics that can be alarmed on directly.

- **A** — X-Ray traces requests inside your application. A Route 53 health check would need a public endpoint on the router and still would not report tunnel state.
- **C** — RUM measures real users' sessions in their browsers (a reasonable complement), but Health Dashboard reports AWS-side events, not your tunnel going down.
- **D** — Canaries from one Region measure from AWS, not from users' locations and networks, and flow logs show traffic but not tunnel state.

**Objective:** SOA-C03 Skill 5.3.5 — configure and analyze CloudWatch network monitoring services.
</details>

## 13. Before you move on — self-check

- [ ] Which two common metrics require the CloudWatch agent, and why?
- [ ] Basic vs. detailed monitoring — what actually changes?
- [ ] Management events vs. data events — which is on by default?
- [ ] How long is CloudTrail Event History free, and how do you keep logs longer?
- [ ] CloudTrail vs. Config — one question each answers
- [ ] When does a scenario call for X-Ray rather than CloudWatch?
- [ ] Name five Systems Manager capabilities
- [ ] What can CloudWatch dashboards, the CloudWatch agent, and EventBridge each contribute to an operations workflow?
- [ ] How do CloudWatch Internet Monitor, VPN/Direct Connect metrics, and VPC Flow Logs differ?
- [ ] How do CloudWatch, EventBridge, Systems Manager Automation, Kiro, and AWS DevOps Agent fit together without skipping verification?
- [ ] What do you inspect first when a CloudFormation deployment fails?
- [ ] StackSets with service-managed vs. self-managed permissions — which handles accounts added to an OU later?
- [ ] StackSets vs. AWS RAM — copy vs. share
- [ ] Where should Terraform state live, and why does locking matter?
- [ ] What do Managed Prometheus and Managed Grafana each do?
- [ ] Which Bedrock logging must you enable to audit prompts and responses?
- [ ] How do you verify that an automated remediation actually resolved the issue?
- [ ] What two things must be in place for Session Manager to work?
- [ ] StackSets vs. nested stacks
- [ ] `DeletionPolicy` vs. stack policy vs. termination protection
- [ ] Name the six deployment strategies and the signal phrase for each
- [ ] Which strategy gives the fastest rollback, and what does it cost?

---

**Next:** Module 11 — Migration & Data Transfer, then Module 12 — the capstone reference architectures and mixed drills. Use the operational troubleshooting loop for CloudOps questions and the architecture-selection method for SAA questions.
