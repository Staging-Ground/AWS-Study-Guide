# Module 3 — Compute

**Covers:** `[BOTH]` · **CloudOps emphasis:** fleet operations, AMI maintenance, scaling, and health-check troubleshooting · **Est. time:** 5–6 hrs
**Diagrams:**
- [Compute Selection Decision Tree](https://lucid.app/lucidchart/6c7555c2-3053-4f01-8258-b682aacc811b/edit)
- [ASG & ALB Across Availability Zones](https://lucid.app/lucidchart/3749b1d1-1a3f-485a-9915-1d60700e83a8/edit)

---

## 1. The compute selection decision tree

Walk this top to bottom. The first "yes" is your answer.

```
A workload to run on AWS
│
├─ Event-driven, each run under 15 min? ──────── YES → LAMBDA
│                                                        (pay per request + duration)
├─ Packaged as a container? ─────────────────── YES → Need the k8s API or existing
│                                                       k8s tooling?
│                                                       ├─ YES → EKS
│                                                       └─ NO  → ECS
│                                                     …then, need control of the hosts?
│                                                       ├─ NO  → FARGATE launch type
│                                                       └─ YES → EC2 launch type
│
├─ Queued batch jobs with dependencies? ─────── YES → AWS BATCH
│
├─ Standard web app, trade control for less ─── YES → ELASTIC BEANSTALK / App Runner
│  ops work?                                             / Lightsail
│
└─ Needs OS control, specific OS, BYOL, ─────── YES → EC2 + AUTO SCALING GROUP
   long-running processes?                              behind a load balancer
```

**The direction heuristic — this is the actual exam skill.** Certain phrases push you *down* the list toward managed services, others push you *up* toward EC2:

| Pushes toward Lambda/Fargate | Pushes toward EC2 |
|---|---|
| "reduce operational overhead" | "legacy application" |
| "no dedicated ops staff" | "specific operating system" |
| "minimize management" | "BYOL / licensing tied to cores" |
| "unpredictable, spiky traffic" | "requires kernel access" |
| "pay only for what we use" | "process runs for hours" |

**Cross-cutting: Spot.** Independent of where you land, if the workload tolerates interruption — batch, CI runners, stateless web behind an ASG, EMR, rendering — layer Spot on top for up to 90% off with a 2-minute interruption notice.

---

## 2. EC2 instance families

You don't need to memorize instance sizes, but you do need to map a workload description to a letter.

| Family | Optimized for | Scenario language |
|---|---|---|
| **T** (t3, t4g) | Burstable, general purpose | "low traffic most of the time," dev/test, small apps |
| **M** (m6i, m7g) | Balanced general purpose | "general purpose," web/app servers |
| **C** (c6i, c7g) | Compute | "CPU-intensive," batch, HPC, gaming servers, encoding |
| **R** (r6i) | Memory | "memory-intensive," in-memory caches, large datasets |
| **X**, **z1d** | Extreme memory | SAP HANA, huge in-memory databases |
| **I** (i4i), **D** | Storage / IOPS | "high random IOPS," NoSQL, data warehousing |
| **P**, **G**, **Inf** | GPU / accelerated | ML training, inference, graphics rendering |

**T-family burst behavior is testable.** T instances earn CPU credits when idle and spend them when busy. Run out and you throttle — unless **unlimited mode** is on, which lets you burst beyond credits for an extra charge. "Application slows down under sustained load on a t3.micro" → credits exhausted.

**Graviton (`g` suffix: m6g, c7g)** are ARM-based and cheaper for equivalent performance. "Reduce cost with better price-performance" → Graviton, assuming the workload can be recompiled.

### Optimize with metrics, tags, and recommendations

Start with workload evidence, not instance-size guesses. Compare CloudWatch CPU, network, memory (when collected by the agent), and EBS throughput/IOPS against the application's latency and throughput needs. **AWS Compute Optimizer** uses utilization history to recommend right-sizing and suitable resource options; validate a recommendation against peak periods and application requirements before applying it.

Resource tags do not measure performance. They help identify and group the resources in scope, preserve owner/environment context, and target approved Systems Manager automations or reports consistently. A good operational sequence is: filter the affected tagged resources, inspect their metrics and application impact, compare recommendations, then make and verify a controlled change.

---

## 3. Purchase options

Covered in depth in Module 10 §3. The short version for compute context:

| Option | Discount | Commitment | Use when |
|---|---|---|---|
| On-Demand | baseline | none | Unpredictable, short-term |
| Reserved Instance | up to ~72% | 1 or 3 yr, specific attributes | Steady, known family |
| Savings Plans | up to ~72% | 1 or 3 yr, $/hour | Steady but flexible |
| Spot | up to ~90% | none, 2-min notice | Interruption-tolerant |
| Dedicated Instance | premium | optional | Hardware isolation |
| Dedicated Host | premium | optional | BYOL, socket/core visibility |
| Capacity Reservation | **none** | none | Guarantee capacity in an AZ |

**Dedicated Instance vs. Dedicated Host** is the pair most often confused. Both give single-tenant hardware. Only the **Host** gives you visibility into sockets and physical cores, which is what socket-bound licensing (Windows Server, Oracle) requires. So: "hardware isolation for compliance" → Dedicated Instance. "BYOL with per-core licensing" → **Dedicated Host**.

---

## 4. Placement groups

| Type | Arrangement | Use for |
|---|---|---|
| **Cluster** | Packed into one AZ, same rack | Lowest latency, highest throughput — HPC, tightly coupled |
| **Spread** | Each instance on distinct hardware, max 7 per AZ | Small number of critical instances that must not fail together |
| **Partition** | Groups on separate racks, up to 7 partitions per AZ | Large distributed systems — HDFS, Cassandra, Kafka |

**Cluster trades resilience for performance** (one AZ, one rack — correlated failure). **Spread trades scale for resilience** (7 per AZ hard limit). If a question says "hundreds of instances" and "spread placement group," it's wrong on the limit alone.

---

## 5. AMIs, user data, and metadata

- **AMI** = OS + configuration + optionally pre-installed software. Region-scoped; **copy an AMI to use it in another Region.**
- **Golden AMI** pattern: bake dependencies in to cut boot time. The alternative is **user data**, a bootstrap script that runs once at first launch.
- **EC2 Image Builder** automates building, testing, versioning, and distributing AMIs (and container images). Use it to keep a repeatable golden-image pipeline rather than manually patching and copying AMIs.
- **Instance metadata service** at `169.254.169.254` exposes instance details and IAM role credentials.
- **IMDSv2** requires a session token (PUT then GET) specifically to defeat SSRF attacks. "Prevent credential theft via SSRF" → enforce IMDSv2.

**Faster launches** → golden AMI. **Configuration that changes per environment** → user data. Both together is common.

---

## 6. Auto Scaling Groups

### The components

- **Launch template** — AMI, instance type, key pair, security groups, user data, IAM instance profile. **Versioned.** Launch *configurations* are legacy and don't support newer features like mixed instance types; the exam prefers templates.
- **min / desired / max** — the ASG works to keep `desired` healthy instances, between `min` and `max`.
- **Multiple subnets across AZs** — this is what makes the ASG highly available. It balances instances across them automatically.

### Scaling policies

| Policy | How it works | When it's the answer |
|---|---|---|
| **Target tracking** | Pick a metric and a target value (e.g. CPU at 50%); AWS manages the rest | **The default correct answer.** Simplest, least config |
| **Step scaling** | Different adjustments depending on how far the alarm is breached | Need finer control at different load levels |
| **Simple scaling** | One adjustment, then waits for the cooldown | Legacy; rarely the best answer |
| **Scheduled** | Scale at known times | "traffic spikes every weekday at 9am," "month-end batch" |
| **Predictive** | ML forecast from historical patterns | "recurring but variable patterns," warm capacity ahead of demand |

**Scheduled + target tracking together** is a common correct combination for "predictable daily pattern plus unpredictable spikes."

### Health checks — a reliable exam trap

- **EC2 health check** (default) only looks at instance status checks — is the VM alive?
- **ELB health check** asks whether the **application** responds on the configured path.

If the app hangs or crashes while the instance stays up, only the ELB health check notices. "Instances remain in service despite the application being unresponsive" → **change the ASG health check type to ELB.**

### Lifecycle hooks

Pause an instance at `Pending:Wait` (before it enters service) or `Terminating:Wait` (before it's removed) so you can bootstrap configuration, register with an external system, or **drain connections and upload logs** before termination. "Must extract logs before instances terminate" → lifecycle hook.

### Other details worth knowing

- **Cooldown period** prevents thrashing by blocking further scaling immediately after an activity
- **Warm pools** keep pre-initialized instances ready to cut scale-out time for slow-booting apps
- **Termination policy** defaults to the oldest launch configuration/template, then closest to the next billing hour
- **Scale out** = add instances (horizontal). **Scale up** = bigger instance (vertical, requires a restart). The exam nearly always wants horizontal.

---

## 7. Containers

### ECS

- **Task definition** — the blueprint (image, CPU, memory, ports, IAM task role, logging). Roughly the equivalent of a pod spec.
- **Service** — maintains N running tasks, integrates with an ALB target group.
- **Two launch types:**

| | EC2 launch type | Fargate launch type |
|---|---|---|
| You manage | The container instances (patching, scaling, capacity) | Nothing — no servers |
| Billing | Per EC2 instance, whether tasks fill it or not | Per task vCPU/memory per second |
| Best for | Steady, dense workloads where you can pack instances | Variable workloads, minimal ops |
| Networking | Multiple modes | `awsvpc` only — each task gets its own ENI |

**Task role vs. execution role** — a distinction that gets tested. The **task role** is what your application code uses to call AWS services. The **execution role** is what ECS itself uses to pull the image from ECR and write logs.

### EKS

Managed Kubernetes control plane. You still manage worker nodes unless you use Fargate profiles or managed node groups. **IRSA** (IAM Roles for Service Accounts) maps a Kubernetes service account to an IAM role — this is the EKS equivalent of an instance profile.

**ECS vs. EKS** — the tell is almost always "existing Kubernetes tooling / manifests / multi-cloud portability / the team knows k8s" → EKS. Otherwise ECS is simpler and cheaper (no control plane charge).

### ECR

Managed private container registry. Integrates with IAM, supports image scanning and lifecycle policies for cleaning up old images.

**Your leverage:** the ECS task definition ≈ pod spec mapping is sound, and EKS is close to what you already run on OpenShift. The genuine difference is that EKS gives you the vanilla Kubernetes API without OpenShift's added layer — no Routes (use Ingress/ALB Controller), no built-in registry (use ECR), no SCCs (use Pod Security Standards plus IAM).

---

## 8. Lambda

### The execution model

Event source → Lambda invokes a function → runs in an isolated environment → returns.

| Limit | Value |
|---|---|
| Max execution time | **15 minutes** |
| Memory | 128 MB – 10 GB (**CPU scales with memory**) |
| `/tmp` storage | 512 MB – 10 GB |
| Synchronous payload | 6 MB |
| Deployment package | 50 MB zipped, 250 MB unzipped; 10 GB as a container image |

**"CPU scales with memory"** is the fix for a surprising number of Lambda performance questions. If a function is CPU-bound and slow, *raise the memory allocation* — you get more CPU, and the shorter duration often makes it cost the same or less.

### Concurrency

- **Reserved concurrency** — caps a function's maximum concurrent executions (and guarantees it that capacity). Use to protect a downstream database from being overwhelmed.
- **Provisioned concurrency** — keeps environments pre-initialized. **This is the cold start answer.**

"Consistent low latency for a user-facing API" → provisioned concurrency. "A Lambda is overwhelming our RDS instance" → reserved concurrency (or RDS Proxy — see Module 5).

### Lambda in a VPC

Attaching a function to a VPC lets it reach private resources (RDS, ElastiCache, internal services). Consequences: it then needs a **NAT Gateway to reach the internet or public AWS APIs**, unless you use VPC endpoints. "Lambda in a VPC can't reach S3" → add a gateway endpoint or a NAT route.

### When Lambda is wrong

Runs longer than 15 minutes, needs persistent local state, needs a specific OS or kernel access, or is a steady high-throughput workload where containers are cheaper. "Long-running process" is a direct disqualifier.

---

## 9. The other compute services

- **Elastic Beanstalk** — you upload code, AWS provisions the EC2/ASG/ELB underneath and you retain access to it. Deployment policies: all-at-once, rolling, rolling with additional batch, immutable, blue/green. "Deploy a web app without managing infrastructure, but keep the ability to look underneath" → Beanstalk.
- **App Runner** — even simpler; source or container to a running HTTPS service, fully managed.
- **Lightsail** — fixed monthly price, bundled compute/storage/networking. "Simple, predictable pricing," "very small business," "simple website."
- **AWS Batch** — manages job queues, dependencies, and provisions compute (including Spot) to run them. "Thousands of batch jobs with dependencies" → Batch, not a hand-built ASG.
- **Outposts / Wavelength / Local Zones** — see Module 1.

---

## 10. Discriminators — quick recall

| If the scenario says… | The answer is… |
|---|---|
| Event-driven, short-running, spiky | **Lambda** |
| Long-running process (> 15 min) | **Not Lambda** — ECS/Fargate or EC2 |
| Containers, minimal ops overhead | **ECS on Fargate** |
| Existing Kubernetes manifests/tooling | **EKS** |
| Cold starts hurting API latency | **Provisioned concurrency** |
| Lambda overwhelming a database | **Reserved concurrency** (or RDS Proxy) |
| Lambda function is CPU-bound and slow | **Increase memory** |
| App unresponsive but instances stay in service | **ASG health check type → ELB** |
| Must drain/upload logs before termination | **Lifecycle hook** |
| Predictable daily traffic pattern | **Scheduled scaling** |
| Simplest possible scaling config | **Target tracking** |
| BYOL with per-core licensing | **Dedicated Host** |
| Hardware isolation for compliance only | **Dedicated Instance** |
| Lowest inter-node latency for HPC | **Cluster placement group** |
| Critical instances must not share hardware | **Spread placement group** |
| Distributed system, rack-aware (Cassandra/HDFS) | **Partition placement group** |
| Better price-performance, can recompile | **Graviton** |
| Fault-tolerant batch, minimize cost | **Spot** |
| Fixed predictable monthly bill, simple app | **Lightsail** |

---

## 11. Scenario drills

---

**Q1.** An application processes uploaded video files. Each job takes 45 minutes. The workload is bursty — sometimes zero jobs, sometimes hundreds. The team wants minimal operational overhead. What should be recommended?

- **A.** AWS Lambda triggered by S3 events
- **B.** Elastic Beanstalk with a fixed instance count
- **C.** An ECS service on Fargate, with tasks triggered from an SQS queue
- **D.** A single large EC2 instance running continuously

<details><summary>Answer</summary>

**C.** Fargate has no execution time limit, requires no server management, scales to zero when the queue is empty, and scales out with demand.

- **A** — 45 minutes exceeds Lambda's hard **15-minute** limit. This is a disqualifier, not a tradeoff.
- **B** — a fixed instance count fails the bursty requirement in both directions.
- **D** — a single instance can't absorb hundreds of concurrent jobs and burns money when idle.

**Pattern:** any duration over 15 minutes eliminates Lambda instantly. Check that first.
</details>

---

**Q2.** An Auto Scaling group behind an ALB is running instances that have become unresponsive to HTTP requests, but the ASG is not replacing them. What is the most likely cause?

- **A.** The ASG health check type is set to EC2 rather than ELB
- **B.** The instances are in a different AZ from the ALB
- **C.** The ALB has no listener rule configured
- **D.** The ASG's desired capacity is set too low

<details><summary>Answer</summary>

**A.** With the EC2 health check type, the ASG only monitors instance status checks. The VM is healthy, so from the ASG's perspective nothing is wrong — even though the application is dead. Switching to the ELB health check makes the ASG act on the load balancer's application-level check.

- **B** — the ALB would mark cross-AZ targets unhealthy or unreachable, which is a different symptom.
- **C** — with no listener rule, no traffic would reach the instances at all, and the ALB health check would fail visibly.
- **D** — desired capacity controls *how many* instances run, not whether unhealthy ones get replaced.

**Pattern:** "instance is up but the app is down, and nothing is being replaced" is the ELB-health-check question. It appears frequently.
</details>

---

**Q3.** A company must run Oracle Database on AWS using existing licenses that are bound to physical CPU sockets. What EC2 option is required?

- **A.** Reserved Instances
- **B.** A cluster placement group
- **C.** Dedicated Instances
- **D.** Dedicated Hosts

<details><summary>Answer</summary>

**D.** Only Dedicated Hosts give visibility into and control over the physical sockets and cores, which is what socket-bound BYOL licensing requires.

- **A** — Reserved Instances are a *billing* construct with no bearing on tenancy or licensing.
- **B** — placement groups control physical proximity for latency, not tenancy.
- **C** — Dedicated Instances also run on single-tenant hardware, but you get no socket/core visibility and can't satisfy the license audit.

**Pattern:** "BYOL," "socket-based," "core-based licensing" → Dedicated Host. "Compliance requires isolated hardware" (with no licensing mention) → Dedicated Instance.
</details>

---

**Q4.** A Lambda function that resizes images is timing out. It is CPU-bound and currently allocated 256 MB of memory. What is the most effective fix?

- **A.** Increase the timeout to 15 minutes
- **B.** Increase the memory allocation
- **C.** Move the function into a VPC
- **D.** Enable provisioned concurrency

<details><summary>Answer</summary>

**B.** Lambda allocates CPU proportionally to memory. Raising memory gives the function more CPU, which for a CPU-bound task cuts duration — often enough that the total cost stays flat or drops.

- **A** — a longer timeout lets a slow function keep running slowly. It doesn't make it faster, and it raises cost.
- **C** — a VPC attachment adds networking, not compute. If anything it adds ENI setup latency.
- **D** — provisioned concurrency eliminates *cold starts*. It has no effect on the speed of the execution itself.

**Pattern:** "Lambda is slow and CPU-bound" → more memory. This is counterintuitive enough that it's a favorite question.
</details>

---

**Q5.** A financial application runs 500 tightly coupled HPC nodes that require the lowest possible network latency between them. Which placement strategy should be used?

- **A.** Partition placement group
- **B.** Spread placement group
- **C.** Instances distributed across three Availability Zones
- **D.** Cluster placement group

<details><summary>Answer</summary>

**D.** Cluster placement groups pack instances close together in a single AZ, delivering the lowest latency and highest per-flow throughput — exactly what tightly coupled HPC needs.

- **A** — partition groups isolate racks for fault tolerance in distributed data stores, adding latency rather than minimizing it.
- **B** — spread groups are limited to **7 instances per AZ** and deliberately separate hardware, which is the opposite goal. 500 instances is impossible.
- **C** — spanning AZs maximizes resilience but introduces cross-AZ latency, defeating the stated requirement.

**Pattern:** cluster = performance (accepting correlated failure). Spread = resilience (accepting a 7-per-AZ cap). Partition = large distributed data systems.
</details>

---

**Q6.** An ecommerce site has predictable traffic increases every weekday from 8–10 a.m., plus unpredictable spikes during flash sales. What scaling configuration is most appropriate?

- **A.** Simple scaling with a long cooldown
- **B.** A fixed instance count sized for peak
- **C.** Scheduled scaling for the morning increase, plus target tracking on CPU utilization
- **D.** Manual scaling ahead of each event

<details><summary>Answer</summary>

**C.** Scheduled scaling pre-warms capacity for the known pattern (avoiding the lag of reactive scaling), and target tracking handles the unpredictable spikes automatically.

- **A** — simple scaling reacts slowly and a long cooldown makes it worse during flash sales.
- **B** — sizing for peak wastes money for most of the day and still may not cover a flash sale.
- **D** — manual scaling fails the "unpredictable" half outright.

**Pattern:** when a scenario names both a *predictable* and an *unpredictable* pattern, the answer combines scheduled and dynamic scaling.
</details>

---

**Q7.** A team runs containerized microservices and wants to use their existing Kubernetes manifests, Helm charts, and kubectl workflows on AWS with as little control-plane management as possible. What should be used?

- **A.** EC2 instances running a self-managed Kubernetes cluster
- **B.** Amazon EKS with managed node groups or Fargate profiles
- **C.** Amazon ECS with the Fargate launch type
- **D.** AWS Elastic Beanstalk with a multi-container Docker platform

<details><summary>Answer</summary>

**B.** EKS provides a managed Kubernetes control plane that speaks the standard API, so existing manifests, Helm charts, and kubectl all work unchanged.

- **A** — self-managed Kubernetes means running and patching etcd and the control plane yourself, contradicting "as little control-plane management as possible."
- **C** — ECS is AWS-proprietary. Task definitions are not Kubernetes manifests, so everything would need rewriting.
- **D** — Beanstalk's Docker platform doesn't provide the Kubernetes API.

**Pattern:** "existing Kubernetes tooling / manifests / Helm / kubectl" is the EKS signature. Without it, ECS is usually the simpler and cheaper answer.
</details>

---

**Q8.** An ASG terminates instances during scale-in, but the operations team needs application logs uploaded to S3 before each instance disappears. What should be implemented?

- **A.** A lifecycle hook on the terminating state
- **B.** Termination protection on the instances
- **C.** A longer ASG cooldown period
- **D.** A CloudWatch alarm on the scale-in event

<details><summary>Answer</summary>

**A.** A `Terminating:Wait` lifecycle hook pauses termination, giving a script or automation time to upload logs before the instance is released.

- **B** — termination protection blocks the ASG from scaling in at all, defeating the purpose of scale-in.
- **C** — cooldown governs the interval between scaling *activities*, not the shutdown sequence of an individual instance.
- **D** — an alarm notifies you after the fact; it can't hold the instance open.

**Pattern:** "do something before an instance is terminated" or "finish bootstrapping before it enters service" → lifecycle hook.
</details>

---

**Q9.** An operations team must right-size about 400 EC2 instances, but only the production instances owned by the payments team, and only with evidence-based changes. What is the best approach?

- **A.** Resize any instance whose average CPU over the last 24 hours is below 20%
- **B.** Select the instances by their `Owner` and `Environment` tags, review Compute Optimizer recommendations alongside CloudWatch utilization (including agent memory metrics) over a full business cycle, then resize in a controlled change
- **C.** Move the payments instances to a Compute Savings Plan, which right-sizes covered instances automatically
- **D.** Apply Compute Optimizer's recommendations to every instance in the account, since they are based on observed utilization

<details><summary>Answer</summary>

**B.** Tags scope the change to the right resources. Compute Optimizer uses utilization history, but without the CloudWatch agent it cannot see memory, and recommendations should be checked against peak periods before acting.

- **A** — A 24-hour CPU average hides weekly or monthly peaks and ignores memory, network and I/O.
- **C** — Savings Plans discount usage; they never change instance sizes.
- **D** — This ignores the scope (only payments production) and skips validating against peaks and memory.

**Objective:** SOA-C03 Skill 1.3.1 — optimize compute using performance metrics, resource tags and AWS tools.
</details>

## 12. Before you move on — self-check

- [ ] What single fact eliminates Lambda immediately?
- [ ] Which instance family for CPU-intensive work? Memory-intensive? High random IOPS?
- [ ] What happens to a t3 instance that exhausts its CPU credits?
- [ ] Dedicated Instance vs. Dedicated Host — which one for BYOL, and why?
- [ ] The three placement group types and what each trades away
- [ ] EC2 vs. ELB health check — which catches a hung application?
- [ ] Name the five ASG scaling policies and the phrase that signals each
- [ ] ECS task role vs. execution role
- [ ] Fargate vs. EC2 launch type — the two deciding factors
- [ ] Why does raising Lambda memory sometimes make a function *cheaper*?
- [ ] Reserved vs. provisioned concurrency
- [ ] How do CloudWatch metrics, resource tags, and Compute Optimizer each contribute to right-sizing?

---

**Next:** Module 4 — Storage (EBS, EFS, FSx, S3 classes and lifecycle, Storage Gateway).
