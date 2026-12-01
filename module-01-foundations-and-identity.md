# Module 1 — Foundations & Identity

**Covers:** `[CloudOps]` + `[SAA]` · **Est. time:** 3–4 hrs
**Diagrams:** [IAM Policy Evaluation Logic](https://lucid.app/lucidchart/a3b03215-7132-4244-aa7c-3bb5e13ec0d6/edit)

---

## 1. The problem this module solves

Every other module assumes three things you have to get right first: *where* your resources physically live, *who* is responsible when something breaks, and *whether a given API call is permitted*. Get these wrong and the rest of the exam becomes guesswork — a question about RDS Multi-AZ is really a question about AZ fault isolation, and half of all "the application can't reach the bucket" scenarios are IAM evaluation questions wearing a storage costume.

---

## 2. Global infrastructure

### The hierarchy

| Level | What it is | The guarantee it provides |
|---|---|---|
| **Region** | Isolated geographic area (e.g. `us-west-2`), containing at least three AZs in current Regions | Complete independence from other Regions. Data does not leave unless you move it |
| **Availability Zone** | One or more discrete data centers within a Region | Independent power, cooling, networking. **An isolated fault domain** |
| **Edge Location** | Hundreds of PoPs worldwide | Low-latency content delivery and DNS, not compute |
| **Local Zone** | Compute/storage placed near a large metro | Single-digit ms latency for users in one city |
| **Wavelength Zone** | Infrastructure inside 5G carrier networks | Ultra-low latency for mobile/edge devices |
| **Outposts** | AWS-managed racks in *your* data center | Data residency or on-prem latency requirements |

**How to choose a Region — the four factors, in exam order:**
1. **Compliance / data residency** (this one is non-negotiable and always wins when stated)
2. **Latency to users**
3. **Service availability** (not every service exists in every Region)
4. **Cost** (pricing varies by Region)

### Service scoping — high exam value

| Scope | Services |
|---|---|
| **Global** | IAM, Route 53, CloudFront, WAF (for CloudFront), Organizations, Billing |
| **Regional** | VPC, S3 buckets, RDS, Lambda, DynamoDB tables, SQS, ECS |
| **AZ-scoped** | Subnets, EC2 instances, EBS volumes, RDS instances (a single one) |

**Traps built on this:**
- An **EBS volume cannot be attached across AZs.** If a scenario needs shared storage across AZs, EBS is wrong — EFS is right.
- A **subnet lives in exactly one AZ.** "Spanning subnets across AZs" is not a thing; you create one subnet per AZ.
- **S3 bucket names are globally unique, but the data is regional.** Both halves get tested.
- **AZ identifiers are randomized per account** — your `us-east-1a` is not my `us-east-1a`. AWS does this so customers don't all pile into "a". The AZ *ID* (`use1-az1`) is the consistent one.

---

## 3. The Well-Architected Framework

Six pillars. Memorize the names, but more usefully, learn **how each one phrases a question** — that's what tells you which answer the exam wants.

| Pillar | Scenario language that signals it | What the right answer optimizes |
|---|---|---|
| **Operational Excellence** | "reduce manual effort", "the team spends time on…", "automate" | Managed services, IaC, automation |
| **Security** | "least privilege", "encrypted", "audit", "compliance" | Encryption, IAM scoping, logging |
| **Reliability** | "must remain available", "recover from failure", "RTO/RPO" | Multi-AZ, health checks, decoupling, backups |
| **Performance Efficiency** | "latency", "throughput", "scale to handle" | Right service/instance type, caching, edge |
| **Cost Optimization** | "most cost-effective", "minimize spend", "without over-provisioning" | Right-sizing, Spot/Reserved, lifecycle policies |
| **Sustainability** | "reduce environmental impact", "carbon footprint" | Right-sizing, managed services, efficient Regions |

> **⚔️ Pillar collision.** SAA questions routinely satisfy two pillars while sacrificing a third. Read the question for the *stated constraint* — if it says "most cost-effective solution that maintains high availability," high availability is a hard requirement and cost is the tiebreaker among the surviving options. Answers that are cheapest but break the hard requirement are the most common trap.

**Design principles worth knowing by name:** stop guessing capacity, test at production scale, automate to make experimentation easier, allow for evolutionary architectures, drive architectures using data, improve through game days.

---

## 4. Shared Responsibility Model

The one-line version: **AWS is responsible for security *of* the cloud; you are responsible for security *in* the cloud.**

The useful version is that the line *moves depending on the service model*:

| You are responsible for | EC2 (IaaS) | RDS (PaaS) | Lambda / S3 (Managed) |
|---|---|---|---|
| Physical facilities | AWS | AWS | AWS |
| Hardware, host OS, hypervisor | AWS | AWS | AWS |
| **Guest OS patching** | **You** | AWS | AWS |
| **Database engine patching** | **You** | AWS (you pick the window) | N/A |
| Network/firewall config (SG, NACL) | **You** | **You** | **You** |
| **IAM permissions** | **You** | **You** | **You** |
| **Data encryption choices** | **You** | **You** | **You** |
| **Your data & its classification** | **You** | **You** | **You** |
| Application code | **You** | **You** | **You** |

**Constants regardless of service:** IAM configuration, your data, and network access controls are *always* yours. If an answer choice says "AWS will manage your IAM policies" or "AWS classifies your data," it's wrong.

**Shared-responsibility check:** "Who is responsible for patching the operating system of an RDS instance?" — AWS. "Of an EC2 instance?" — you. The service model changes the answer.

---

## 5. IAM

### The principals

| Entity | What it is | When it's the right answer |
|---|---|---|
| **Root user** | The account owner, unlimited power | **Never** for daily work. Lock it: MFA, no access keys, use only for the handful of tasks that require it (closing the account, changing support plan, some billing settings) |
| **IAM user** | A long-lived identity for a human | Individual people who need console/CLI access — and only when Identity Center isn't in play |
| **IAM group** | A collection of users | Applying permissions to many people at once. **Groups cannot be nested, and a group is not a principal** — you can't make a group the `Principal` of a policy |
| **IAM role** | A set of permissions assumed temporarily, no long-term credentials | **Almost always the exam's preferred answer.** Applications on EC2, cross-account access, federated users, AWS services acting on your behalf |
| **Federated identity** | External IdP (SAML/OIDC/AD) mapped to a role | Existing corporate directory; no duplicate identities in AWS |

> **The single most reliable IAM heuristic on the exam:** if an answer choice involves **storing access keys** — on an EC2 instance, in code, in a config file, in an AMI — it is wrong. The right answer is an **IAM role**. Almost without exception.

### The policy types

| Type | Attached to | Grants or limits? |
|---|---|---|
| **Identity-based** | User, group, or role | **Grants** |
| **Resource-based** | The resource itself (S3 bucket policy, KMS key policy, SQS queue policy) | **Grants** — and includes a `Principal` element |
| **Permissions boundary** | A user or role | **Limits only** — sets a ceiling, never grants |
| **SCP** (Organizations) | An OU or account | **Limits only** — never grants, and applies to *everything* in the account including the root user |
| **Session policy** | Passed during `AssumeRole` | **Limits only** — narrows the role for that session |

### Policy structure

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "AllowReadOnBucket",
    "Effect": "Allow",
    "Action": ["s3:GetObject"],
    "Resource": "arn:aws:s3:::my-bucket/*",
    "Condition": {
      "IpAddress": {"aws:SourceIp": "203.0.113.0/24"},
      "Bool": {"aws:MultiFactorAuthPresent": "true"}
    }
  }]
}
```

`Version` is a fixed date string, not your version number — `2012-10-17` is the current one and using anything else silently breaks variables and condition operators.

**Condition keys worth recognizing:** `aws:SourceIp`, `aws:MultiFactorAuthPresent`, `aws:PrincipalOrgID`, `aws:RequestedRegion`, `s3:x-amz-server-side-encryption`, `aws:SecureTransport`.

### Evaluation logic — the core rule

**Explicit DENY > Explicit ALLOW > Implicit DENY (the default).**

Everything starts denied. An `Allow` anywhere in an applicable policy flips it. A single explicit `Deny` anywhere flips it back permanently — no number of `Allow` statements can override it.

Full order of evaluation is in the [Lucid flowchart](https://lucid.app/lucidchart/a3b03215-7132-4244-aa7c-3bb5e13ec0d6/edit). The part people miss:

- **Same account:** an identity-based policy **OR** a resource-based policy allowing the action is sufficient.
- **Cross-account:** you need **BOTH** — an `Allow` in the resource-based policy of the account that owns the resource, **and** an `Allow` in the identity-based policy of the calling principal. This is tested constantly.

### STS and temporary credentials

`AssumeRole` returns an access key, secret key, **and a session token** (all three must be used together). Roles are how you do:
- **EC2 → AWS services** (via an instance profile — retrieve credentials from the metadata service, never hardcode)
- **Cross-account access** (trust policy in the target account names the source account; the source principal needs `sts:AssumeRole`)
- **Federation** (SAML 2.0, OIDC, or IAM Identity Center)
- **AssumeRoleWithWebIdentity** for mobile/web apps (or Cognito, which wraps it)

**IMDSv2** is session-oriented (`PUT` a token, then use it) and exists specifically to defeat SSRF attacks that could otherwise read role credentials off the metadata endpoint. "Prevent credential theft via SSRF" → enforce IMDSv2.

### IAM Identity Center vs. IAM users

Identity Center (formerly AWS SSO) is the modern answer for **human** access across multiple accounts: one identity source, permission sets applied across accounts, no per-account IAM users. When a scenario says "hundreds of employees across dozens of accounts" or "our existing Active Directory," Identity Center is almost always the intended answer over creating IAM users.

---

## 6. Discriminators — the quick recall table

| If the scenario says… | The answer is… | Because… |
|---|---|---|
| App on EC2 needs to call S3 | **IAM role via instance profile** | Never store keys on an instance |
| Existing corporate AD, no new identities | **Federation / IAM Identity Center** | Avoid duplicate identity stores |
| Grant temporary access to a third party | **IAM role with external ID** | Temporary credentials, confused-deputy protection |
| Prevent *any* user in an account from using a Region | **SCP** | Applies account-wide, including root |
| Let a developer create roles but no more powerful than their own | **Permissions boundary** | Caps maximum permissions |
| Give another AWS account access to a bucket | **Bucket policy + identity policy** | Cross-account requires both |
| Users must use MFA for sensitive actions | **Condition: `aws:MultiFactorAuthPresent`** | Enforced in policy, not by hope |
| Shared storage across multiple AZs | **EFS, not EBS** | EBS is AZ-scoped |
| Who patches the OS? | EC2 = you · RDS/Lambda = AWS | Line moves with service model |

---

## 7. Mapping from your OpenShift/DevOps world

| You know | AWS analogue | Where the analogy holds |
|---|---|---|
| ServiceAccount | IAM role (+ instance profile / IRSA) | Workload identity, no static creds |
| Role / RoleBinding | IAM policy / policy attachment | Permissions bound to an identity |
| SCC (Security Context Constraints) | Permissions boundary / SCP | Ceilings on what's allowed |
| Namespace isolation | AWS account isolation | The real blast-radius boundary |

**Where it actively misleads — worth flagging:**

1. **No namespace scoping.** IAM policies aren't scoped by container; a role's permissions apply account-wide unless you scope them with `Resource` ARNs and conditions.
2. **Deny-wins is global.** In k8s RBAC there are no deny rules — permissions are purely additive. In IAM, one explicit `Deny` in one policy kills the request regardless of what else allows it. This trips up nearly everyone coming from Kubernetes.
3. **The account is the isolation boundary, not the VPC.** People assume VPC ≈ namespace. It isn't — a VPC is a network boundary, not a permissions boundary. Multi-account with Organizations is the AWS answer to hard isolation.

---

## 8. Scenario drills

---

**Q1.** A company runs an application on EC2 instances that needs to read objects from an S3 bucket. The security team requires that no long-term credentials exist on the instances. What should a solutions architect recommend?

- **A.** Create an IAM user, generate access keys, and store them in `/etc/aws/credentials` on each instance
- **B.** Embed the access keys in the application code and encrypt the code repository
- **C.** Create an IAM role with S3 read permissions and attach it to the instances via an instance profile
- **D.** Store access keys in the EC2 user data script

<details><summary>Answer</summary>

**C.** An IAM role delivers temporary, automatically rotated credentials through the instance metadata service — nothing long-lived on disk.

- **A** — access keys are long-term credentials by definition; encrypting the file doesn't change that, and the instance must decrypt it anyway.
- **B** — encrypting the repo protects the repo, not the running instance. The keys still exist and still leak.
- **D** — user data is retrievable from the metadata service by anything running on the instance. This is *worse* than a file.

**Pattern:** any answer containing "access keys" plus "EC2" is wrong.
</details>

---

**Q2.** An organization has an SCP attached to an OU that denies all actions in `eu-west-1`. An IAM user in an account within that OU has the `AdministratorAccess` policy attached. What happens when the user tries to launch an EC2 instance in `eu-west-1`?

- **A.** The action is denied by the SCP
- **B.** The action succeeds only if the user has MFA enabled
- **C.** The action succeeds because SCPs only apply to roles, not users
- **D.** The action succeeds — `AdministratorAccess` grants all actions

<details><summary>Answer</summary>

**A.** An explicit `Deny` in an SCP cannot be overridden by any identity-based policy, including `AdministratorAccess`.

- **B** — MFA is irrelevant; no condition changes an explicit `Deny` unless the deny itself is conditional.
- **C** — false. SCPs apply to all IAM principals in the account, including the root user.
- **D** — misunderstands the hierarchy. `AdministratorAccess` is an `Allow`, and explicit `Deny` beats explicit `Allow`.

**Pattern:** SCP + `AdministratorAccess` in the same question is almost always testing deny-wins.
</details>

---

**Q3.** Account A owns an S3 bucket. A role in Account B needs to write objects to it. Which configuration is required?

- **A.** A bucket policy in Account A allowing the Account B role to `s3:PutObject`
- **B.** An identity-based policy in Account B allowing `s3:PutObject` on the bucket
- **C.** VPC peering between the two accounts
- **D.** Both A and B

<details><summary>Answer</summary>

**D.** Cross-account access requires an `Allow` on **both** sides — the resource owner's resource-based policy and the caller's identity-based policy.

- **A** alone — insufficient for a *role* in Account B; the role's own policy must also permit the action. (Note: for an IAM *user* accessing via a bucket policy that names the user directly, the bucket policy can suffice — but roles need both, and the exam's default framing is "both.")
- **B** alone — Account B can't unilaterally grant itself access to another account's resource.
- **C** — VPC peering is network connectivity. S3 access is an API/IAM concern, not a routing one.

**Pattern:** "cross-account" is a two-sided-policy question until proven otherwise.
</details>

---

**Q4.** A company must ensure that data for a new application never leaves Germany for regulatory reasons. Which is the primary architectural decision?

- **A.** Use CloudFront to cache content in Germany
- **B.** Deploy in the `eu-central-1` Region and use SCPs to deny resource creation elsewhere
- **C.** Enable encryption at rest with KMS
- **D.** Enable S3 Cross-Region Replication to a German bucket

<details><summary>Answer</summary>

**B.** Region selection is the control that satisfies data residency; SCPs with `aws:RequestedRegion` enforce it so no one can accidentally deploy elsewhere.

- **A** — CloudFront caches at edge locations *worldwide*; this actively works against the requirement.
- **C** — encryption protects data confidentiality, not its geographic location. Encrypted data in the wrong country is still in the wrong country.
- **D** — replication *copies* data, meaning it now exists in two places. The original still sits wherever it was.

**Pattern:** compliance/residency = Region choice + SCP enforcement, never encryption alone.
</details>

---

**Q5.** Which of the following is a customer responsibility under the Shared Responsibility Model for Amazon RDS?

- **A.** Patching the underlying host operating system
- **B.** Patching the database engine
- **C.** Configuring security groups controlling access to the DB instance
- **D.** Replacing failed hardware in the data center

<details><summary>Answer</summary>

**C.** Network access control is always the customer's job, on every service.

- **A** — with RDS you have no host OS access; AWS handles it. This would be your job on EC2.
- **B** — AWS applies engine patches; you choose the maintenance window. (Note the nuance: *scheduling* is yours, *performing* is AWS's.)
- **D** — physical infrastructure is always AWS.

**Pattern:** the constants — IAM, network config, and your data — are yours on every service.
</details>

---

**Q6.** A solutions architect needs to allow a team of developers to create IAM roles for their applications, but must guarantee those roles can never be granted more permissions than the developers themselves have. What should be used?

- **A.** A permissions boundary attached to the developer roles
- **B.** An IAM group containing the developers
- **C.** A resource-based policy on IAM
- **D.** A service control policy on the account

<details><summary>Answer</summary>

**A.** A permissions boundary sets the maximum permissions an identity can have, and can be required as a condition on the role-creation action so any role they create inherits a boundary.

- **B** — groups organize and grant permissions; they impose no ceiling on what a member can create.
- **C** — IAM itself doesn't take resource-based policies in this sense. Distractor.
- **D** — an SCP applies to the whole account uniformly; it can't express "no more than the creating developer has," and it would restrict everyone.

**Pattern:** "cannot exceed / maximum permissions / delegate safely" → permissions boundary.
</details>

---

**Q7.** An application spans two Availability Zones. Instances in both AZs need concurrent read-write access to the same file data. Which storage should be used?

- **A.** An EBS volume attached to an instance in each AZ
- **B.** Instance store volumes replicated by a cron job
- **C.** An EBS snapshot restored in each AZ
- **D.** Amazon EFS mounted from instances in both AZs

<details><summary>Answer</summary>

**D.** EFS is a regional, multi-AZ shared file system supporting concurrent access from many instances.

- **A** — an EBS volume exists in a single AZ and cannot be attached across AZs. (Even EBS Multi-Attach is same-AZ only, and requires a cluster-aware file system.)
- **B** — instance store is ephemeral and lost on stop/terminate. A cron job is not concurrent access, it's eventual divergence.
- **C** — restoring a snapshot creates two independent volumes that immediately drift apart. Not shared data.

**Pattern:** "shared across AZs" + "file" → EFS. This is the AZ-scoping trap from §2 in practice.
</details>

---

**Q8.** A startup wants to reduce the operational burden of running its web application and has no dedicated operations staff. Which Well-Architected pillar most directly addresses this concern, and what does it favor?

- **A.** Performance Efficiency — favoring larger instance types
- **B.** Operational Excellence — favoring managed services and automation
- **C.** Reliability — favoring multi-AZ deployments
- **D.** Cost Optimization — favoring Spot Instances

<details><summary>Answer</summary>

**B.** "Reduce operational burden" / "no dedicated ops staff" is the signature phrasing of Operational Excellence, and the answer is managed and serverless services.

- **A** — bigger instances address performance, and do nothing for ops burden.
- **C** — reliability is about surviving failure, not reducing toil. Multi-AZ actually adds some operational complexity.
- **D** — Spot *increases* operational complexity, since you must handle interruptions.

**Pattern:** "small team / no ops staff / reduce management overhead" → the managed or serverless option, nearly every time.
</details>

---

## 9. Before you move on — self-check

You should be able to answer these without looking:

- [ ] What is the *actual* guarantee an AZ provides, and what does that imply for EBS?
- [ ] Name all six Well-Architected pillars and the phrase that signals each
- [ ] Who patches the OS on EC2? On RDS? On Lambda?
- [ ] State the policy evaluation precedence in one sentence
- [ ] What's required for cross-account resource access that isn't required same-account?
- [ ] What does an SCP do that an IAM policy cannot?
- [ ] Why is "store the access key on the instance" always wrong?
- [ ] Which three services are global rather than regional?

---

**Next:** Module 10 — Cost, Billing & Governance (moved up per the study schedule).
