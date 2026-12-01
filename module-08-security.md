# Module 8 — Security

**Covers:** `[BOTH]` · **CloudOps emphasis:** access troubleshooting, audit, and continuous compliance · **Est. time:** 4–5 hrs
**Diagrams:**
- [Security Services by Layer](https://lucid.app/lucidchart/6ac6299a-511a-4306-9649-80a0f939327a/edit)
- [Encryption & Secrets Selection](https://lucid.app/lucidchart/e8b93377-0ea5-4d85-8c82-66597794851d/edit)

---

## 1. Defense in depth — identify the layer first

Most "which security service" questions are really asking **which layer the threat lives at**. Get the layer right and the service usually follows.

| Layer | Services |
|---|---|
| **Edge / Internet** | Shield, WAF, CloudFront, Route 53 |
| **Network / VPC** | Security groups, NACLs, Network Firewall, GWLB, VPC endpoints |
| **Host / Compute** | Inspector, Patch Manager, Session Manager, IMDSv2 |
| **Identity** | IAM, Identity Center, Cognito, STS, SCPs |
| **Data** | KMS, CloudHSM, Secrets Manager, Parameter Store, ACM, Macie |
| **Detect / Audit** | GuardDuty, Detective, Security Hub, CloudTrail, Config |

---

## 2. Encryption at rest — KMS

### The three key types

| Type | Who controls it | Key policy editable? | Cost |
|---|---|---|---|
| **AWS owned** | AWS, shared across accounts, invisible to you | No | Free |
| **AWS managed** (`aws/s3`, `aws/rds`) | AWS, one per service per account, auto-rotated yearly | **No** | Free |
| **Customer managed** | You — creation, policy, rotation, disable, delete | **Yes** | Per key per month + API calls |

**Any scenario involving cross-account key sharing, custom key policies, controlling rotation, or auditing key usage requires a customer managed key.** AWS managed keys can't do those things, which is exactly why they're the distractor.

**Key deletion has a mandatory waiting period** (7–30 days). You can disable a key immediately, but never delete one instantly — an answer claiming immediate deletion is wrong.

### Envelope encryption — why KMS scales

KMS has a **4 KB limit** on direct encryption, so it never encrypts your bulk data. Instead:

1. Your service asks KMS for a **data key**
2. KMS returns it twice — **plaintext** and **encrypted under your KMS key**
3. The service encrypts the data locally with the plaintext key, then **discards the plaintext key from memory**
4. The **encrypted data key is stored alongside the ciphertext**
5. To decrypt: send the encrypted data key to KMS, get the plaintext back, decrypt locally

This is how S3, EBS, RDS, and every other integrated service work. "Encrypt large amounts of data with KMS" → envelope encryption, not direct KMS calls.

### KMS vs. CloudHSM

| | KMS | CloudHSM |
|---|---|---|
| Tenancy | Multi-tenant, managed | **Dedicated single-tenant hardware** |
| Key control | AWS manages the HSMs | **You control the keys entirely** |
| AWS access | AWS can operate the service | **AWS has no access to your keys** |
| Compliance | FIPS 140-2 Level 3 (validated HSMs) | **FIPS 140-2 Level 3, you administer** |
| Integration | Native with nearly every AWS service | Via custom key store or PKCS#11/JCE |

**Choose CloudHSM only when the scenario states** a single-tenant HSM requirement, that AWS must have no access to the keys, or a specific regulatory mandate that KMS can't satisfy. Otherwise KMS, every time — it's simpler, cheaper, and integrated.

### Service-specific encryption

- **S3** — SSE-S3 (AWS keys, default), SSE-KMS (your key, auditable, supports key policies), SSE-C (you supply the key each request), or client-side
- **EBS / RDS** — KMS-based, set at creation. **Encrypt an existing resource** by snapshot → copy with encryption → restore
- **Enforce encryption** via a bucket policy condition on `s3:x-amz-server-side-encryption`, or SCPs

---

## 3. Encryption in transit

- **TLS everywhere.** Certificates come from **ACM** — free for public certs used with AWS resources, with automatic renewal.
- **ACM certificates for CloudFront must be in `us-east-1`.** For an ALB, the certificate lives in the ALB's Region. This is a favorite detail.
- **Enforce TLS on S3** with a bucket policy denying requests where `aws:SecureTransport` is false.
- **Direct Connect is private but NOT encrypted.** If a scenario requires both, run an **IPsec VPN over the DX connection** (also in Module 2).

---

## 4. Secrets management

| | Secrets Manager | SSM Parameter Store |
|---|---|---|
| **Automatic rotation** | **Yes** — built-in for RDS, Redshift, DocumentDB | **No** (you'd build it with Lambda) |
| Cost | Per secret per month + API calls | **Standard tier is free** |
| Cross-account access | Yes, via resource policy | Advanced tier |
| Size | 64 KB | 4 KB standard, 8 KB advanced |
| Encryption | KMS, always | SecureString type, KMS |

**The discriminator is rotation.** "Automatically rotate database credentials every 30 days" → **Secrets Manager**, no alternative. "Store configuration values and non-rotating secrets at the lowest cost" → **Parameter Store**.

---

## 5. Edge protection

### Shield

- **Shield Standard** — free, automatic, always on for all customers. Protects against common L3/L4 volumetric DDoS.
- **Shield Advanced** — paid subscription. Adds L7 protection, 24/7 access to the **Shield Response Team**, and **cost protection** so you aren't billed for the scaling triggered by an attack. That billing protection is a frequently-tested detail.

### WAF

Layer 7 rules applied to CloudFront, ALB, API Gateway, AppSync, or Cognito. Handles:
- SQL injection and cross-site scripting
- **Rate-based rules** (rate limiting per IP)
- IP allow/deny lists, **geo-blocking**
- **Managed rule groups** from AWS and marketplace vendors

**WAF vs. Shield vs. security groups vs. Network Firewall:** WAF inspects **HTTP content**. Shield handles **DDoS volume**. Security groups and NACLs filter by **IP and port** with no content awareness. Network Firewall does **VPC-wide L3–L7 inspection** across protocols.

"Block SQL injection attempts" → WAF. "Absorb a large volumetric attack" → Shield. "Block a specific IP range at the subnet" → NACL. "Intrusion detection across all VPC traffic" → Network Firewall.

---

## 6. The five detection services

People blur these constantly. One line each:

| Service | What it does |
|---|---|
| **GuardDuty** | **Finds threats** — analyzes CloudTrail, VPC Flow Logs, and DNS logs with ML to detect compromised instances, crypto mining, unusual API calls |
| **Inspector** | **Finds vulnerabilities** — scans EC2, ECR container images, and Lambda for CVEs and unintended network exposure |
| **Macie** | **Finds sensitive data** — discovers and classifies PII in S3 |
| **Detective** | **Investigates a finding** — builds a graph to determine root cause and scope |
| **Security Hub** | **Aggregates findings** from all of the above plus partners, and scores against standards (CIS, PCI DSS) |

Four of these produce findings; only **Security Hub collects them**. "Single pane of glass for security findings across accounts" → Security Hub.

**Current exam terminology:** the SOA-C03 guide names **AWS Security Agent**. AWS currently identifies its penetration-testing agent as part of **AWS Continuum**, formerly AWS Security Agent. It supports application security work such as context-aware testing and validated findings; it complements, rather than replaces, GuardDuty, Inspector, Config, or Security Hub. See [AWS Continuum](https://aws.amazon.com/continuum/).

---

## 7. The three audit services

Another reliably confused trio:

| Service | Answers |
|---|---|
| **CloudTrail** | **Who** called which API, when, from where |
| **AWS Config** | **What** the configuration is now, what it was, and whether it's compliant |
| **CloudWatch** | **How** the resource is performing |

- "Who deleted the S3 bucket?" → **CloudTrail**
- "Which buckets are currently public / did this resource drift from our standard?" → **Config**
- "Is CPU too high?" → **CloudWatch**

**Config rules** can be AWS-managed or custom (Lambda), and support **auto-remediation** via SSM Automation. Control Tower's **detective guardrails** are Config rules; its **preventive guardrails** are SCPs.

### Access analysis and policy testing

- **IAM Access Analyzer** identifies resource policies that grant access to external principals and can help validate policies against intended access. Use its findings to investigate unintended access; it does not replace CloudTrail's record of who actually made an API call.
- **IAM Policy Simulator** evaluates whether a principal's policies allow or deny a particular request. Use it to troubleshoot an authorization decision before changing a policy; it does not change permissions or prove that a resource is reachable over the network.

**Access Analyzer vs. policy simulator:** use Access Analyzer to find or validate access exposure; use the simulator to test a specific principal/action/resource decision; use CloudTrail to audit recorded API activity.

---

## 8. Identity for application users

**Cognito** is for your application's **end users**, not employees.

- **User pools** — the user directory. Sign-up, sign-in, MFA, social and SAML federation. Returns JWT tokens. Integrates with ALB and API Gateway as an authorizer.
- **Identity pools (federated identities)** — exchange an identity (from a user pool or a social provider) for **temporary AWS credentials** to access AWS services directly.

**IAM Identity Center is for your workforce**; **Cognito is for your customers**. Mixing them up is the intended trap.

**Directory Service** covers the AD scenarios: **AWS Managed Microsoft AD** (full managed AD in AWS), **AD Connector** (proxy to on-prem AD, no directory in AWS), **Simple AD** (small, low-cost, Samba-based).

---

## 9. Discriminators — quick recall

| If the scenario says… | The answer is… |
|---|---|
| Automatically rotate database credentials | **Secrets Manager** |
| Store config values at lowest cost | **SSM Parameter Store** |
| FIPS 140-2 Level 3, AWS must not access keys | **CloudHSM** |
| Control key policy, cross-account key use, audit | **Customer managed KMS key** |
| Encrypt large volumes of data with KMS | **Envelope encryption** |
| Free TLS certificate that auto-renews | **ACM** |
| Certificate for CloudFront | **ACM in `us-east-1`** |
| Private *and* encrypted hybrid link | **VPN over Direct Connect** |
| Block SQL injection / rate-limit by IP | **AWS WAF** |
| Protection against DDoS billing spikes | **Shield Advanced** |
| Detect compromised instances / crypto mining | **GuardDuty** |
| Scan EC2 and container images for CVEs | **Inspector** |
| Find PII stored in S3 | **Macie** |
| Investigate the root cause of a finding | **Detective** |
| Single view of findings across accounts | **Security Hub** |
| Who deleted the resource? | **CloudTrail** |
| Which resources are non-compliant right now? | **AWS Config** |
| Shell access with no open inbound ports | **Session Manager** |
| Prevent SSRF stealing instance credentials | **IMDSv2** |
| Sign-up and sign-in for app customers | **Cognito user pool** |
| Temporary AWS credentials for app users | **Cognito identity pool** |
| Employee SSO across AWS accounts | **IAM Identity Center** |
| On-prem AD without storing a directory in AWS | **AD Connector** |

---

## 10. Scenario drills

---

**Q1.** A company must rotate its RDS database credentials every 30 days automatically, with no application downtime and no custom code. What should be used?

- **A.** IAM database authentication
- **B.** AWS Secrets Manager with rotation enabled
- **C.** A KMS customer managed key storing the password
- **D.** SSM Parameter Store with a SecureString parameter

<details><summary>Answer</summary>

**B.** Secrets Manager has native rotation for RDS, including a Lambda rotation function AWS provides, so no custom code is needed.

- **A** — IAM database authentication is a legitimate alternative approach, but it *replaces* passwords rather than rotating them, and the question specifically asks about rotating credentials.
- **C** — KMS manages encryption keys, not credentials. It doesn't store or rotate passwords.
- **D** — Parameter Store stores secrets securely but has **no built-in rotation**. You'd write and maintain the Lambda yourself, contradicting "no custom code."

**Pattern:** "automatic rotation" is Secrets Manager's single defining feature and the whole basis of this comparison.
</details>

---

**Q2.** A security team needs to know which IAM user deleted a production S3 bucket last Tuesday. Which service provides this?

- **A.** AWS CloudTrail
- **B.** Amazon GuardDuty
- **C.** Amazon CloudWatch
- **D.** AWS Config

<details><summary>Answer</summary>

**A.** CloudTrail records API calls — the identity, the action, the time, and the source IP. That's exactly the question being asked.

- **B** — GuardDuty might flag the deletion as suspicious *if* it matched a threat pattern, but it isn't an audit log and won't reliably answer this.
- **C** — CloudWatch handles metrics and logs about performance, not an audit trail of who did what.
- **D** — Config would show that the bucket existed and no longer does, and could show configuration history, but it doesn't identify the caller.

**Pattern:** "who did it" is always CloudTrail. "What is the current or past configuration" is Config. These two are swapped as distractors constantly.
</details>

---

**Q3.** A financial regulator requires that encryption keys be stored in a dedicated single-tenant hardware security module that AWS personnel cannot access. What should be used?

- **A.** SSE-C with keys held by the application
- **B.** KMS with an AWS managed key
- **C.** AWS CloudHSM
- **D.** KMS with a customer managed key

<details><summary>Answer</summary>

**C.** CloudHSM provides dedicated single-tenant HSMs where you alone control the keys and AWS has no access to them.

- **A** — SSE-C means you supply keys per request, but it says nothing about where those keys are stored and provides no HSM.
- **B** — AWS managed keys live in AWS's multi-tenant KMS infrastructure and you can't even edit the key policy.
- **D** — customer managed keys give you control over policy and rotation, but the HSMs are still multi-tenant and AWS-operated. The "single-tenant" and "AWS cannot access" requirements aren't met.

**Pattern:** "dedicated," "single-tenant HSM," or "AWS must have no access" is the CloudHSM trigger. Absent those exact phrases, KMS wins on simplicity and cost.
</details>

---

**Q4.** An application behind an ALB is receiving SQL injection attempts and traffic floods from a small set of IP addresses. What combination best addresses this?

- **A.** AWS Shield Standard
- **B.** Network ACLs denying the IP addresses
- **C.** Security groups restricting inbound traffic
- **D.** AWS WAF with managed rule groups and a rate-based rule

<details><summary>Answer</summary>

**D.** WAF inspects HTTP request content, so it can identify SQL injection patterns via managed rule groups, and rate-based rules throttle abusive IPs.

- **A** — Shield Standard defends against L3/L4 volumetric DDoS. SQL injection is a layer 7 application attack it doesn't address.
- **B** — NACLs can block the IPs, but attackers rotate addresses, and NACLs still can't inspect payloads.
- **C** — security groups filter by IP, port, and protocol. They cannot see request content, so SQL injection passes straight through an allowed port.

**Pattern:** content inspection means WAF. Anything phrased as "IP and port" is a security group or NACL, and neither sees inside the request.
</details>

---

**Q5.** A company wants to detect whether any EC2 instances are communicating with known cryptocurrency mining domains, using existing log sources and requiring no agents. What should be enabled?

- **A.** AWS Config
- **B.** Amazon GuardDuty
- **C.** Amazon Macie
- **D.** Amazon Inspector

<details><summary>Answer</summary>

**B.** GuardDuty analyzes CloudTrail, VPC Flow Logs, and DNS logs with threat intelligence and ML. Crypto mining detection is one of its named finding types, and it requires no agents.

- **A** — Config evaluates resource configuration compliance, not runtime behavior.
- **C** — Macie classifies sensitive data in S3. Unrelated to network behavior.
- **D** — Inspector scans for software vulnerabilities and network exposure, not active malicious behavior, and historically involved an agent for EC2.

**Pattern:** "detect threats / suspicious behavior / compromised instances" → GuardDuty. "Find vulnerabilities" → Inspector. "Find sensitive data" → Macie. Learn all three as a set.
</details>

---

**Q6.** An operations team needs shell access to EC2 instances in private subnets for troubleshooting, without opening inbound ports, managing SSH keys, or running a bastion host. What should be used?

- **A.** EC2 Instance Connect over the public internet
- **B.** A site-to-site VPN with SSH access
- **C.** AWS Systems Manager Session Manager
- **D.** A bastion host in a public subnet

<details><summary>Answer</summary>

**C.** Session Manager connects through the SSM agent making an *outbound* call, so no inbound ports open, no SSH keys exist, and sessions are logged to CloudTrail and optionally S3/CloudWatch.

- **A** — EC2 Instance Connect still requires inbound SSH access on port 22.
- **B** — a VPN provides connectivity but you'd still be managing SSH keys and open ports on the instances.
- **D** — a bastion is exactly what the question excludes, and it requires an open inbound port plus key management.

**Pattern:** "no open ports," "no SSH keys," "no bastion" is Session Manager's exact pitch, and it's also an auditability answer.
</details>

---

**Q7.** A mobile application needs to let users sign in with Google or Facebook and then upload files directly to an S3 bucket using temporary AWS credentials scoped to each user. What should be used?

- **A.** IAM users created for each application user
- **B.** Cognito user pool only
- **C.** IAM Identity Center
- **D.** Cognito user pool for authentication plus an identity pool for AWS credentials

<details><summary>Answer</summary>

**D.** The user pool (or the social provider directly) handles authentication; the identity pool exchanges that identity for temporary, scoped AWS credentials that permit direct S3 access.

- **A** — creating IAM users per application user doesn't scale, and IAM is not designed for consumer identity.
- **B** — a user pool authenticates and issues JWTs, but doesn't by itself produce AWS credentials for calling S3.
- **C** — Identity Center is workforce SSO for employees across AWS accounts, not consumer sign-in.

**Pattern:** user pool = **who you are**; identity pool = **what AWS you may touch**. If the requirement includes direct AWS service access, you need both.
</details>

---

**Q8.** A company must ensure all objects uploaded to an S3 bucket are encrypted with a specific KMS key, and must reject any upload that isn't. What should be implemented?

- **A.** A bucket policy denying `s3:PutObject` when the encryption header doesn't specify the required KMS key
- **B.** An SCP denying unencrypted uploads
- **C.** Enable default encryption on the bucket
- **D.** Enable Macie on the bucket

<details><summary>Answer</summary>

**A.** A bucket policy with a `Deny` conditioned on `s3:x-amz-server-side-encryption` and `s3:x-amz-server-side-encryption-aws-kms-key-id` actively rejects non-compliant uploads.

- **B** — an SCP could restrict principals within your organization, but it can't govern external uploaders and is a blunt instrument for a per-bucket requirement.
- **C** — default encryption silently encrypts objects that arrive without an encryption header, which is useful but doesn't **reject** anything. The question says uploads must be refused.
- **D** — Macie discovers sensitive data after the fact. It has no enforcement role.

**Pattern:** "reject" or "deny" means an explicit policy condition. "Ensure it happens" without rejection could be default encryption. Read the verb carefully.
</details>

---

**Q9.** Trusted Advisor's security checks flag several security groups that allow `0.0.0.0/0` on port 22. The team must remove the exposure, keep administrators' shell access, and stop the problem coming back. Which approach best meets all three requirements?

- **A.** Narrow the rules to the corporate IP range, then re-run the Trusted Advisor check every week
- **B.** Enable GuardDuty so that SSH brute-force attempts are detected
- **C.** Remove the rules, move administrators to Systems Manager Session Manager, and add the AWS Config `restricted-ssh` rule with automatic remediation
- **D.** Add network ACL deny rules for port 22 and leave the security group rules unchanged

<details><summary>Answer</summary>

**C.** Session Manager gives shell access with no inbound ports, the rules can then be deleted, and a Config rule with remediation keeps them from returning.

- **A** — This reduces exposure, but a weekly manual check does not prevent drift, and port 22 stays open to a wide range.
- **B** — GuardDuty detects attacks; it does not remove the exposure.
- **D** — Layering a NACL over a bad rule leaves the security group misconfigured, and the next person to edit the NACL undoes the fix.

**Objective:** SOA-C03 Skill 4.1.4 — implement remediation based on Trusted Advisor security checks.
</details>

## 11. Before you move on — self-check

- [ ] The three KMS key types, and which one you need for cross-account or custom policies
- [ ] Walk through envelope encryption in five steps
- [ ] What two phrases select CloudHSM over KMS?
- [ ] Where must an ACM certificate live for CloudFront?
- [ ] Is Direct Connect encrypted? What's the fix?
- [ ] Secrets Manager vs. Parameter Store — the one deciding feature
- [ ] What does Shield Advanced add beyond Standard? (Name three things)
- [ ] WAF vs. security group — why can't a security group stop SQL injection?
- [ ] One line each for GuardDuty, Inspector, Macie, Detective, Security Hub
- [ ] CloudTrail vs. Config vs. CloudWatch — one question each answers
- [ ] IAM Access Analyzer vs. IAM Policy Simulator — which question does each answer?
- [ ] A Trusted Advisor security check flags open SSH. What remediation removes it *and* keeps it from coming back?
- [ ] What current AWS product name corresponds to the exam guide's AWS Security Agent?
- [ ] Cognito user pool vs. identity pool
- [ ] Why is Session Manager preferred over a bastion host?

---

**Next:** Module 9 — Observability, Ops & IaC (CloudWatch, Systems Manager, CloudFormation, deployment strategies). Expect this one to go fast given your background.
