# SOA-C03 Domain Practice — AWS Certified CloudOps Engineer – Associate

This original practice set is organized by the current SOA-C03 exam domains. It is not an exam dump or a substitute for the official exam guide. Questions use exam-style operational scenarios; there are no labs or hands-on tasks.

The number of questions per domain roughly follows the official weights (22 / 22 / 22 / 16 / 18%). Wrong answers are written to be plausible: each one is something a candidate with partial knowledge might pick, and the explanation says why it fails. Several questions are **Select TWO**, as on the real exam.

**How to use it:** answer every question in a domain before opening any answers. For each miss, reread the explanation, then the module listed in the study plan's blueprint crosswalk.

## Domain 1 — Monitoring, Logging, Analysis, Remediation, and Performance Optimization (22%)

### Q1. EC2 memory alarm

An operations team needs an alarm when memory utilization on a fleet of EC2 Linux instances exceeds 85%. CPU and network metrics already appear in CloudWatch, but no memory metric exists. What should the team do?

- **A.** Opt the instances in to AWS Compute Optimizer and alarm on its memory utilization findings
- **B.** Install the CloudWatch agent to publish memory metrics, then alarm on them
- **C.** Create a CloudWatch Logs metric filter that extracts memory values from the instances' system log
- **D.** Enable detailed monitoring on the instances so memory is published at 1-minute intervals

<details><summary>Answer and explanations</summary>

**Correct: B.** EC2 metrics come from the hypervisor, which cannot see guest operating-system memory. The CloudWatch agent runs inside the guest and publishes memory (and disk) metrics.

- **A:** Compute Optimizer itself needs agent-collected memory metrics to factor memory in, and it produces recommendations, not alarmable metrics.
- **C:** System logs are not shipped to CloudWatch Logs without an agent, and a log line is a poor source for a utilization metric.
- **D:** Detailed monitoring increases the frequency of the existing hypervisor metrics; it does not add memory.

**Objective:** Skill 1.1.2 — configure the CloudWatch agent to collect metrics and logs.
</details>

### Q2. Reduce alarm noise

On-call engineers are paged every time average CPU on a web tier exceeds 80%, even when users are unaffected. The team wants a page only when high CPU coincides with elevated ALB target 5XX errors, while keeping the individual alarms visible on dashboards. What should it configure?

- **A.** A composite alarm whose rule requires both alarms to be in ALARM, with the paging action on the composite alarm only
- **B.** An anomaly detection band on the CPU alarm instead of a static threshold
- **C.** More evaluation periods on the CPU alarm so short spikes no longer trigger it
- **D.** A metric math alarm that adds CPU utilization and the 5XX count and alarms on the sum

<details><summary>Answer and explanations</summary>

**Correct: A.** Composite alarms combine the states of other alarms with AND/OR/NOT logic. Removing actions from the child alarms keeps them visible without paging.

- **B:** Anomaly detection changes the CPU threshold but still ignores the 5XX condition.
- **C:** Longer evaluation reduces noise from spikes but still pages on CPU alone, without regard to user impact.
- **D:** Adding two unrelated metrics does not express "both conditions are true"; a large value of either one can trip the sum.

**Objective:** Skill 1.1.3 — configure and troubleshoot CloudWatch alarms, including composite alarms.
</details>

### Q3. Alarm on an application log event

An application writes JSON logs to CloudWatch Logs. The team needs an alarm when `"event":"PaymentFailed"` appears more than 20 times in 5 minutes, with the least operational overhead. What should it do?

- **A.** Export the log group to S3 every five minutes and query it with Athena on a schedule
- **B.** Enable CloudTrail data events for the log group and alarm on the `PutLogEvents` count
- **C.** Create a subscription filter that streams the log group to a Lambda function, which counts events and publishes a custom metric
- **D.** Create a metric filter on the log group that counts matching events, then create a CloudWatch alarm on the resulting metric

<details><summary>Answer and explanations</summary>

**Correct: D.** Metric filters turn matching log events into a CloudWatch metric with no code, and alarms work on that metric directly.

- **A:** Export tasks are not designed for near-real-time alerting, and the pipeline adds latency and moving parts.
- **B:** `PutLogEvents` counts measure log ingestion, not how many payment failures the logs contain.
- **C:** This works, but it adds a function to build, run and maintain for something a metric filter does natively.

**Objective:** Skill 1.1.1 — configure monitoring and logging, including metric filters.
</details>

### Q4. Automatic compliance remediation

The AWS Config managed rule `s3-bucket-public-read-prohibited` flags buckets that allow public reads. The team wants noncompliant buckets fixed automatically, with an execution record for each fix and as little custom code as possible. What should it configure?

- **A.** The AWS Foundational Security Best Practices standard in Security Hub for the account
- **B.** An EventBridge rule on Config compliance changes that invokes a custom Lambda function to rewrite the bucket policy
- **C.** Automatic remediation on the Config rule using an AWS-provided Systems Manager Automation runbook
- **D.** The Trusted Advisor S3 bucket permissions check, with a weekly refresh and email notification

<details><summary>Answer and explanations</summary>

**Correct: C.** Config rules support automatic remediation actions that run SSM Automation runbooks, and AWS publishes runbooks for common fixes. Automation keeps an execution history.

- **A:** Security Hub reports a finding for the same issue; enabling a standard does not fix anything.
- **B:** This works, but it means writing and maintaining custom code when a managed runbook exists.
- **D:** Trusted Advisor detects the problem but does not remediate it.

**Objective:** Skills 1.2.1 and 1.2.3 — automate remediation and run Systems Manager Automation runbooks.
</details>

### Q5. EBS performance that falls off

A database on EC2 uses a 500 GiB gp2 volume. Performance is good for roughly the first 30 minutes of each batch run, then I/O latency climbs. The `BurstBalance` metric drops to zero during each run. What is the most cost-effective fix?

- **A.** Enable fast snapshot restore on the volume's most recent snapshot
- **B.** Change the volume to gp3 with Elastic Volumes and provision the sustained IOPS
- **C.** Change the volume to st1, which is optimized for sustained throughput
- **D.** Modify the volume to io2 Block Express and provision the maximum IOPS the volume supports

<details><summary>Answer and explanations</summary>

**Correct: B.** gp2 baseline IOPS scale with size (3 IOPS per GiB, so 1,500 here), and the burst bucket runs out under sustained load. gp3 provides a 3,000 IOPS baseline with no bursting, lets you provision IOPS independently of size, and costs less per GiB. Elastic Volumes changes the type without detaching.

- **A:** Fast snapshot restore removes first-read latency on volumes created from snapshots; it has nothing to do with burst credits.
- **C:** st1 is an HDD type for large sequential I/O; database random I/O would get worse.
- **D:** io2 would remove the bottleneck but at a much higher cost than the workload needs.

**Objective:** Skill 1.3.2 — analyze EBS performance metrics and optimize volume types.
</details>

### Q6. Database load from one statement

An RDS for PostgreSQL instance shows high CPU during peak hours. Performance Insights shows that most database load comes from one `UPDATE` statement, and a proactive recommendation suggests a missing index on the table it updates. What should the team do first?

- **A.** Act on the recommendation: add the index or tune the statement, then recheck the load
- **B.** Add a read replica and route the statement to the replica endpoint
- **C.** Scale the instance up two sizes so the statement has more CPU headroom
- **D.** Convert the instance to a Multi-AZ deployment so that query load is shared with the standby instance

<details><summary>Answer and explanations</summary>

**Correct: A.** Performance Insights has already pointed to the cause. Fixing an inefficient statement is usually cheaper and more effective than adding capacity, and the same tool verifies the result.

- **B:** Read replicas are read-only; an `UPDATE` must run on the primary.
- **C:** Scaling up may mask the problem temporarily, at an ongoing cost, without fixing the inefficient access path.
- **D:** A Multi-AZ standby does not serve traffic in a Multi-AZ DB instance deployment.

**Objective:** Skill 1.3.5 — monitor RDS metrics and use Performance Insights recommendations.
</details>

### Q7. Large uploads from far away (Select TWO)

Users in Asia upload 5 GB files to an S3 bucket in `us-east-1`. Uploads are slow, and a dropped connection forces the whole file to be uploaded again. Which TWO changes address both problems?

- **A.** Enable Requester Pays on the bucket
- **B.** Use multipart upload so parts upload in parallel and a failed part can be retried on its own
- **C.** Move the bucket's objects to S3 Intelligent-Tiering
- **D.** Enable S3 Transfer Acceleration and have clients use the accelerate endpoint
- **E.** Configure Cross-Region Replication from the bucket to a new bucket in an Asian Region

<details><summary>Answer and explanations</summary>

**Correct: B and D.** Multipart upload adds parallelism and part-level retries. Transfer Acceleration routes the upload to a nearby edge location and over the AWS network to the bucket.

- **A:** Requester Pays changes who is billed for requests and transfer; it does not change performance.
- **C:** Storage classes affect storage cost, not upload speed.
- **E:** Replication copies objects after they reach the source bucket, so the slow upload still happens first.

**Objective:** Skill 1.3.3 — implement S3 performance strategies (multipart upload, Transfer Acceleration).
</details>

## Domain 2 — Reliability and Business Continuity (22%)

### Q8. Scaling queue workers

An Auto Scaling group of EC2 workers processes messages from an SQS queue. The work is I/O-bound: CPU stays near 20% while the queue backlog grows during peaks. Which scaling approach keeps the backlog under control?

- **A.** Scheduled scaling that adds instances at the start of each business day
- **B.** A longer visibility timeout on the queue so messages wait for available workers
- **C.** Target tracking on a custom metric for backlog per instance (visible messages divided by in-service instances)
- **D.** Target tracking on average CPU utilization with a target of 40%

<details><summary>Answer and explanations</summary>

**Correct: C.** Backlog per instance measures the actual work waiting. Tracking it against an acceptable value (latency tolerance divided by processing time) scales the group in proportion to demand.

- **A:** Scheduled scaling only helps if peaks are predictable, and it ignores the measured backlog.
- **B:** Visibility timeout controls redelivery of in-flight messages; it adds no processing capacity.
- **D:** CPU barely moves for I/O-bound work, so the policy would rarely scale out.

**Objective:** Skill 2.1.1 — configure and manage scaling mechanisms in compute environments.
</details>

### Q9. Repeated reads on a relational database

An RDS for MySQL database serves a product catalog. The same few hundred queries account for most of the load, latency rises at peak, and the results can be up to 60 seconds stale. What is the most effective way to reduce database load?

- **A.** Increase the allocated storage to raise the volume's baseline IOPS
- **B.** Place RDS Proxy between the application and the database
- **C.** Convert the database to a Multi-AZ deployment
- **D.** Add an ElastiCache cluster and cache query results with a lazy-loading pattern and a TTL

<details><summary>Answer and explanations</summary>

**Correct: D.** Repeated, staleness-tolerant reads are the ideal caching case. Cache hits never reach the database, and the TTL bounds staleness.

- **A:** More IOPS might help an I/O-bound instance, but it does not remove the repeated work.
- **B:** RDS Proxy pools connections. It does not cache results, so every query still runs.
- **C:** Multi-AZ improves availability; the standby does not serve reads.

**Objective:** Skill 2.1.2 — implement caching to enhance dynamic scalability.
</details>

### Q10. Health check fails, site works

A Route 53 health check on an HTTPS endpoint hosted on EC2 reports the endpoint as unhealthy, but the site loads normally from the corporate network. The instance's security group allows port 443 only from the corporate CIDR range. What is the fix?

- **A.** Enable Evaluate Target Health on the record that points to the instance
- **B.** Allow 443 from the Route 53 health checker IP ranges
- **C.** Raise the health check's failure threshold so transient failures are ignored
- **D.** Change the health check from HTTPS to TCP on port 443

<details><summary>Answer and explanations</summary>

**Correct: B.** Route 53 health checkers probe from AWS-published IP ranges on the internet. If the security group blocks them, every check fails even though users on the allowed network succeed.

- **A:** Evaluate Target Health applies to alias records for AWS resources such as load balancers, and the health check would still be blocked.
- **C:** The checks are failing consistently, not transiently, so a higher threshold changes nothing.
- **D:** A TCP check from the same blocked addresses fails in the same way.

**Objective:** Skill 2.2.1 — configure and troubleshoot Route 53 health checks.
</details>

### Q11. Restore finished, data still missing

An engineer runs an RDS point-in-time restore to 10:42, just before an accidental bulk delete. The restore completes successfully, but the application still shows the data as missing. What is the most likely reason?

- **A.** Point-in-time restore creates a new DB instance with its own endpoint, and the application still points to the original instance
- **B.** The restored instance must finish replicating from the original instance before the data appears
- **C.** Point-in-time restore can only use the most recent daily snapshot, so changes made since midnight were lost
- **D.** Automated backups were disabled, so the restore silently produced an empty database

<details><summary>Answer and explanations</summary>

**Correct: A.** RDS never restores over an existing instance. You get a new instance and must repoint the application, either by changing its connection string or by renaming the instances.

- **B:** A restored instance is independent; it does not replicate from the source.
- **C:** Point-in-time restore replays transaction logs on top of a snapshot, so it can reach any second within the retention window.
- **D:** With automated backups disabled, point-in-time restore is not available at all; it would not run and succeed.

**Objective:** Skill 2.3.2 — restore databases to meet RTO and RPO requirements.
</details>

### Q12. Backups that admins cannot delete (Select TWO)

A company must back up EC2, EBS, RDS and DynamoDB resources daily, keep each recovery point for 35 days, keep copies in a second Region, and prevent anyone — including account administrators — from deleting recovery points early. Which TWO actions meet these requirements?

- **A.** Create an AWS Backup plan with a daily rule, 35-day retention and a cross-Region copy rule
- **B.** Create Amazon Data Lifecycle Manager policies for the volumes and instances
- **C.** Enable S3 Object Lock on a bucket and direct the backups to it
- **D.** Attach an SCP that denies `backup:DeleteRecoveryPoint` to every account
- **E.** Apply AWS Backup Vault Lock in compliance mode to the backup vaults

<details><summary>Answer and explanations</summary>

**Correct: A and E.** AWS Backup covers all four services with one plan and supports cross-Region copies. Vault Lock in compliance mode makes retention immutable, even for the root user, once the grace period ends.

- **B:** Data Lifecycle Manager covers EBS snapshots and EBS-backed AMIs only, not RDS or DynamoDB.
- **C:** AWS Backup stores recovery points in backup vaults, not in a bucket you choose.
- **D:** SCPs do not apply to the management account and can be changed by organization administrators, so they are not an immutable control.

**Objective:** Skill 2.3.1 — automate snapshots and backups with AWS Backup.
</details>

### Q13. Recover overwritten files (Select TWO)

Users sometimes overwrite files by mistake. They need to recover earlier versions of individual files themselves from a shared FSx for Windows File Server file system, and earlier versions of documents stored in an S3 bucket. Which TWO actions meet these requirements?

- **A.** Configure S3 Intelligent-Tiering with the archive access tiers
- **B.** Enable shadow copies on the FSx for Windows File Server file system
- **C.** Rely on FSx automatic daily backups for individual file recovery
- **D.** Enable S3 Versioning on the bucket
- **E.** Configure Cross-Region Replication on the bucket without enabling versioning

<details><summary>Answer and explanations</summary>

**Correct: B and D.** Shadow copies let Windows users restore previous file versions themselves through the Previous Versions tab. S3 Versioning keeps every version of an object, so an overwritten object can be recovered.

- **A:** Archive tiers lower storage cost; they keep no history of earlier versions.
- **C:** FSx backups restore an entire file system to a new file system. They are not a self-service, per-file recovery path.
- **E:** Replication requires versioning, and copying the current version elsewhere does not preserve the earlier one.

**Objective:** Skill 2.3.3 — implement versioning for storage services (S3, FSx).
</details>

### Q14. Choose a DR procedure

A workload needs an RTO of about 30 minutes and an RPO of 5 minutes at the lowest cost. The database must be continuously replicated to the recovery Region, but application servers can be launched during a failover from prebuilt AMIs. Which strategy fits?

- **A.** Warm standby
- **B.** Backup and restore
- **C.** Multi-site active/active
- **D.** Pilot light

<details><summary>Answer and explanations</summary>

**Correct: D.** Pilot light keeps the core data layer replicating continuously and leaves application capacity off until a disaster. That meets a minutes-level RPO and a tens-of-minutes RTO at low cost.

- **A:** Warm standby meets the targets, but it pays for a scaled-down copy of the application that is always running.
- **B:** Restoring from backups typically takes hours, and the RPO is only as good as the backup interval.
- **C:** Active/active gives near-zero RTO at the highest cost, which is far beyond the stated need.

**Objective:** Skill 2.3.4 — follow disaster recovery procedures (pilot light, warm standby).
</details>

## Domain 3 — Deployment, Provisioning, and Automation (22%)

### Q15. Golden AMI pipeline

A company must rebuild its standard AMI monthly with the latest patches, run tests against it, and automatically distribute it to three Regions and share it with two other accounts. Which approach needs the least custom code?

- **A.** A scheduled Lambda function that calls `CreateImage` on a reference instance, then `CopyImage` and `ModifyImageAttribute`
- **B.** A new launch template version each month that references the latest Amazon Linux AMI
- **C.** An EC2 Image Builder pipeline with a schedule, test components and distribution settings
- **D.** Patch Manager patching of the running instances, using a monthly maintenance window

<details><summary>Answer and explanations</summary>

**Correct: C.** Image Builder handles the build, test, versioning, cross-Region distribution and account sharing of images as a managed pipeline.

- **A:** This can work, but it means writing and maintaining the pipeline yourself.
- **B:** Pointing at the public AMI skips the company's customization and testing entirely.
- **D:** Patch Manager patches existing instances; it does not produce, test or distribute an image.

**Objective:** Skill 3.1.1 — create and manage AMIs and container images (EC2 Image Builder).
</details>

### Q16. Stack update fails on IP addresses

A CloudFormation stack update that raises an Auto Scaling group's desired capacity fails. The stack events show that the subnets have insufficient free IP addresses. What should the team do?

- **A.** Request a higher EC2 On-Demand vCPU quota for the Region
- **B.** Grant the CloudFormation service role broader EC2 and Auto Scaling permissions and retry the update
- **C.** Modify the existing subnets' CIDR blocks to larger ranges
- **D.** Add new, larger subnets (with a secondary VPC CIDR if needed) and use them

<details><summary>Answer and explanations</summary>

**Correct: D.** A subnet's CIDR cannot be changed after creation. Add capacity with new subnets, using a secondary VPC CIDR block if the VPC's range is exhausted.

- **A:** The error is about IP addresses, not instance quotas.
- **B:** Permissions are not the problem; the requested instances have no addresses to use.
- **C:** Subnet CIDRs are immutable.

**Objective:** Skill 3.1.3 — identify and remediate deployment issues (subnet sizing).
</details>

### Q17. Baseline for every account, including new ones

A platform team must deploy a CloudFormation baseline of IAM roles and Config rules to every account in an OU, including accounts created later, without creating any IAM roles in the target accounts by hand. What should it use?

- **A.** CloudFormation StackSets with self-managed permissions targeting the current account IDs
- **B.** A Service Catalog portfolio shared with the OU for account owners to launch
- **C.** CloudFormation StackSets with service-managed permissions and automatic deployment enabled for the OU
- **D.** A nested stack that contains one child stack per account

<details><summary>Answer and explanations</summary>

**Correct: C.** Service-managed StackSets use Organizations to create the required roles for you, and automatic deployment adds the stack to accounts that join the OU later.

- **A:** Self-managed permissions require you to create the administration and execution roles in every account, and new accounts are not added automatically.
- **B:** Service Catalog relies on someone in each account choosing to launch the product, so the baseline is not guaranteed.
- **D:** Nested stacks compose templates within one account and Region; they do not deploy across accounts.

**Objective:** Skill 3.1.4 — provision resources across Regions and accounts (StackSets).
</details>

### Q18. Share a transit gateway

A central networking account owns a transit gateway. Twenty application accounts in the same organization must attach their VPCs to it. What should the networking team do?

- **A.** Share the transit gateway with the organization or OU through AWS Resource Access Manager (AWS RAM)
- **B.** Create a transit gateway in each application account and peer it with the central transit gateway
- **C.** Grant the application accounts `ec2:CreateTransitGatewayVpcAttachment` in an IAM policy in the networking account
- **D.** Create a VPC peering connection from each application VPC to the networking VPC

<details><summary>Answer and explanations</summary>

**Correct: A.** RAM shares the transit gateway so the other accounts can create VPC attachments to it, and sharing with the organization covers future accounts as well.

- **B:** Twenty extra transit gateways add cost and complexity for no benefit.
- **C:** IAM policies in one account cannot grant principals in another account the ability to use its transit gateway; the resource must be shared.
- **D:** Peering bypasses the transit gateway and is not transitive, which defeats the hub design.

**Objective:** Skill 3.1.4 — share resources across accounts (AWS RAM).
</details>

### Q19. Terraform state conflicts

Two engineers ran `terraform apply` against the same environment at the same time, corrupting the state. The configuration is stored in Git. What should the team change?

- **A.** Give each engineer a separate local state file for the shared environment
- **B.** Use an S3 backend with state locking and bucket versioning
- **C.** Commit the `terraform.tfstate` file to the Git repository after every apply
- **D.** Use CloudFormation drift detection to reconcile the Terraform-managed resources

<details><summary>Answer and explanations</summary>

**Correct: B.** A remote backend gives everyone one shared state, locking prevents concurrent applies, and bucket versioning allows recovery from a bad state write.

- **A:** Separate states for one environment guarantee drift and conflicting changes.
- **C:** Git does not lock state, and state files can contain secrets that should not be committed.
- **D:** CloudFormation drift detection only works on CloudFormation stacks.

**Objective:** Skill 3.1.6 — use third-party tools (Terraform, Git) to automate deployment.
</details>

### Q20. Monthly patching with exceptions

A team must patch 300 Linux instances monthly during a 2-hour window, hold back instances tagged `Tier=critical` until a change is approved, and report patch compliance for the fleet. What should it use?

- **A.** Patch Manager with a patch baseline, tag-targeted maintenance windows and compliance reporting
- **B.** An Image Builder pipeline that produces a patched AMI, followed by replacing every instance
- **C.** Run Command to execute the package manager's update command across all instances once a month, then review the output
- **D.** Amazon Inspector with automated scanning enabled for all instances

<details><summary>Answer and explanations</summary>

**Correct: A.** Patch Manager defines which patches apply, maintenance windows control when they run, tags control which instances are targeted, and compliance data shows the result.

- **B:** Rebuilding images is a valid long-term strategy, but it is not how you patch and report on an existing fleet within a window.
- **C:** Run Command can execute the update, but it has no patch baseline and no compliance reporting.
- **D:** Inspector finds vulnerabilities; it does not install patches.

**Objective:** Skill 3.2.1 — use Systems Manager to automate operational processes.
</details>

### Q21. S3 event never reaches EventBridge

An EventBridge rule matches `"source": ["aws.s3"]` and `"detail-type": ["Object Created"]` for one bucket, and its target is a Lambda function with the correct resource policy. Uploads succeed, but the rule never matches. What is the most likely cause?

- **A.** The rule's retry policy is set too low for S3 events
- **B.** The bucket does not have notifications to Amazon EventBridge turned on
- **C.** CloudTrail data events are not enabled for the bucket
- **D.** The bucket's event notification must target an SQS queue before EventBridge can see it

<details><summary>Answer and explanations</summary>

**Correct: B.** S3 sends `Object Created` events to EventBridge only after you turn on EventBridge notifications in the bucket's properties.

- **A:** Retries apply after a rule has matched an event; here nothing matches in the first place.
- **C:** CloudTrail data events produce a different event type (`AWS API Call via CloudTrail`); they are not needed for S3's native EventBridge events.
- **D:** EventBridge delivery is a separate, direct integration that does not depend on S3 event notification targets.

**Objective:** Skills 1.2.2 and 3.2.2 — implement event-driven automation and troubleshoot EventBridge rules.
</details>

## Domain 4 — Security and Compliance (16%)

### Q22. Two access questions (Select TWO)

A developer receives `AccessDenied` on `s3:PutObject`. Before changing anything, the team wants to test which policy produces the denial. Separately, security wants a list of S3 buckets and KMS keys that grant access to principals outside the organization. Which TWO tools fit?

- **A.** The AWS Config managed rule `s3-bucket-public-read-prohibited`
- **B.** The Trusted Advisor Amazon S3 bucket permissions check
- **C.** IAM policy simulator, to evaluate the developer's request against the applicable policies
- **D.** IAM Access Analyzer with the organization as the zone of trust, for external-access findings
- **E.** IAM last-accessed information (Access Advisor) for the developer's role

<details><summary>Answer and explanations</summary>

**Correct: C and D.** The simulator evaluates a specific principal, action and resource, and shows which statement allows or denies it. Access Analyzer reports resources shared outside the zone of trust, including cross-account access.

- **A:** This rule detects public read access, not access granted to specific external accounts.
- **B:** This check flags open bucket permissions, not KMS keys, and it does not evaluate access against your organization boundary.
- **E:** Last-accessed data shows which services a principal has used, not why a request was denied.

**Objective:** Skill 4.1.2 — troubleshoot and audit access issues (Access Analyzer, policy simulator).
</details>

### Q23. Cross-account read of KMS-encrypted objects

A role in Account B reads objects from a bucket in Account A. The objects are encrypted with SSE-KMS using a customer managed key in Account A. The bucket policy and the role's S3 permissions are correct, but `GetObject` returns `AccessDenied` with a KMS-related message. What fixes it?

- **A.** Enable automatic rotation on the customer managed key
- **B.** Change the bucket's default encryption to SSE-S3 so existing objects no longer need KMS
- **C.** Add a `kms:Decrypt` statement for the Account B role to the bucket policy
- **D.** Allow the Account B role `kms:Decrypt` in the key policy, and grant `kms:Decrypt` on the key in the role's IAM policy

<details><summary>Answer and explanations</summary>

**Correct: D.** Cross-account KMS use needs permission in both places: the key policy in the owning account and an IAM policy in the calling account.

- **A:** Rotation creates new key material; it does not change who may use the key.
- **B:** Changing default encryption affects new objects only; existing objects stay encrypted with the KMS key.
- **C:** A bucket policy governs S3 actions and cannot grant KMS permissions.

**Objective:** Skill 4.2.2 — configure and troubleshoot encryption at rest (AWS KMS).
</details>

### Q24. Certificate missing from CloudFront

A team requests a public certificate in ACM in `eu-west-1` for a custom domain. When it configures a CloudFront distribution, the certificate does not appear in the list. What should it do?

- **A.** Upload the certificate to the IAM certificate store in `eu-west-1`
- **B.** Switch the certificate from DNS validation to email validation
- **C.** Request or import the certificate in ACM in `us-east-1`
- **D.** Associate the certificate with the distribution's S3 origin bucket

<details><summary>Answer and explanations</summary>

**Correct: C.** CloudFront only uses ACM certificates from the US East (N. Virginia) Region, whatever Region the origin is in.

- **A:** The IAM certificate store is a legacy option, and Region-specific uploads do not solve the problem.
- **B:** The validation method does not change which Region CloudFront reads certificates from.
- **D:** Viewer HTTPS terminates at CloudFront; S3 origins do not take ACM certificates.

**Objective:** Skill 4.2.3 — implement and troubleshoot encryption in transit (ACM).
</details>

### Q25. Secret rotation times out

Secrets Manager rotation for an RDS credential fails. The rotation Lambda function runs in private subnets with no NAT gateway, and its logs show timeouts calling the Secrets Manager API. What is the most direct fix?

- **A.** Make the RDS instance publicly accessible so the rotation function can reach it over the internet
- **B.** Increase the rotation function's memory and timeout
- **C.** Move the credential to a Parameter Store SecureString parameter
- **D.** Add an interface VPC endpoint for Secrets Manager to the function's subnets

<details><summary>Answer and explanations</summary>

**Correct: D.** The function needs a network path to the Secrets Manager API. An interface endpoint provides one without internet access (a NAT gateway would also work).

- **A:** The failing call is to Secrets Manager, not to the database, and exposing the database adds risk.
- **B:** More time does not create a route to the API.
- **C:** Parameter Store has no built-in rotation, so this drops the requirement rather than fixing it.

**Objective:** Skill 4.2.4 — securely store secrets.
</details>

### Q26. Standard compliance rules across the organization

A company wants the same set of AWS Config rules and remediation actions deployed to every account in its organization, with compliance visible from one place. What should it use?

- **A.** An organization conformance pack with a Config aggregator
- **B.** The Trusted Advisor organizational view
- **C.** Security Hub custom insights in a delegated administrator account
- **D.** Config rules created separately in each account's console

<details><summary>Answer and explanations</summary>

**Correct: A.** Conformance packs bundle rules and remediation actions, organization conformance packs deploy them everywhere, and an aggregator gives one compliance view.

- **B:** Trusted Advisor runs a fixed set of AWS checks; it cannot deploy your rules.
- **C:** Insights group existing findings; they do not deploy Config rules.
- **D:** This is manual, prone to drift, and gives no central view.

**Objective:** Skill 4.1.5 — enforce compliance and continuous monitoring (conformance packs).
</details>

## Domain 5 — Networking and Content Delivery (18%)

### Q27. Responses never arrive

Instances in a subnet send requests to a partner network, but the responses never arrive. VPC Flow Logs show the inbound response packets as REJECT. The subnet uses a custom network ACL. What should the operator check?

- **A.** Whether the flow log's aggregation interval is too long to capture the responses
- **B.** Whether the network ACL's inbound rules allow the ephemeral port range used by the responses
- **C.** Whether the route table has a `local` route for the VPC CIDR
- **D.** Whether the security group has an outbound rule allowing the response traffic

<details><summary>Answer and explanations</summary>

**Correct: B.** NACLs are stateless, so return traffic needs its own inbound allow rule, usually for ports 1024–65535.

- **A:** The aggregation interval controls how flows are batched; the REJECT records show the packets are being captured and dropped.
- **C:** The `local` route always exists and cannot be deleted, and it does not handle traffic from a partner network.
- **D:** Security groups are stateful: responses to allowed outbound traffic are permitted automatically.

**Objective:** Skills 5.3.1 and 5.3.2 — troubleshoot VPC configurations and interpret flow logs.
</details>

### Q28. Outbound-only IPv6

Instances in a dual-stack private subnet need outbound IPv6 access to the internet for updates. They must not accept connections initiated from the internet over IPv6. What should the operator configure?

- **A.** A NAT gateway, with a `::/0` route to it in the subnet's route table
- **B.** A gateway VPC endpoint for the package repositories
- **C.** An egress-only internet gateway, with a `::/0` route to it in the subnet's route table
- **D.** An internet gateway, with a `::/0` route to it, relying on the instances having no public IPv4 address

<details><summary>Answer and explanations</summary>

**Correct: C.** An egress-only internet gateway allows outbound IPv6 connections and their responses, and blocks inbound connection attempts. IPv6 addresses are globally unique, so there is no NAT step.

- **A:** NAT gateways translate IPv4 (and support NAT64 for IPv6-to-IPv4); they are not the IPv6 egress path.
- **B:** Gateway endpoints exist only for S3 and DynamoDB.
- **D:** An internet gateway routes IPv6 in both directions; the lack of an IPv4 address does not stop inbound IPv6.

**Objective:** Skill 5.1.1 — configure a VPC, including egress-only internet gateways.
</details>

### Q29. Find the blocking component

Instance A cannot connect to instance B on port 5432 across a VPC peering connection. The operator wants AWS to identify which route table, security group or NACL blocks the path, without generating test traffic. What should the operator use?

- **A.** CloudWatch Internet Monitor for the two VPCs
- **B.** VPC Flow Logs on both instances' network interfaces
- **C.** Network Access Analyzer with a scope covering both VPCs
- **D.** VPC Reachability Analyzer

<details><summary>Answer and explanations</summary>

**Correct: D.** Reachability Analyzer analyzes the configuration between a source and a destination and names the component that blocks the path. It sends no packets.

- **A:** Internet Monitor measures internet-facing application performance, not VPC-to-VPC paths.
- **B:** Flow logs need real traffic and show accept or reject, not which configuration caused it.
- **C:** Network Access Analyzer finds paths that should not exist across many resources; it is not built to diagnose one failing connection.

**Objective:** Skill 5.3.1 — troubleshoot VPC configurations.
</details>

### Q30. Investigate and block DNS lookups (Select TWO)

The security team needs to see which domain names VPC workloads look up, and to block lookups of a known malicious domain. Which TWO features meet these requirements?

- **A.** Route 53 Resolver query logging for the VPCs
- **B.** Route 53 Resolver DNS Firewall with a domain list and a BLOCK rule
- **C.** CloudTrail data events for Route 53
- **D.** An AWS Network Firewall rule that inspects TLS server name indications
- **E.** VPC Flow Logs with the custom log format that includes additional fields

<details><summary>Answer and explanations</summary>

**Correct: A and B.** Query logging records each query name, type and response. DNS Firewall applies allow, block or alert rules to outbound DNS queries from the VPC.

- **C:** CloudTrail records Route 53 API calls such as record changes, not DNS queries made by workloads.
- **D:** Network Firewall can filter traffic by server name, but it does not stop the name from being resolved, and it produces no query log.
- **E:** Flow logs record IP-level flow metadata, never the domain name in a DNS query.

**Objective:** Skills 5.1.3 and 5.2.2 — audit DNS Firewall and implement Route 53 query logging.
</details>

### Q31. Low cache hit ratio

A CloudFront distribution serves product images with a low cache hit ratio. The access logs show the same image paths requested with many different `utm_*` tracking query strings. The images do not vary by query string. What fixes this?

- **A.** Create a wildcard invalidation for `/*` every hour
- **B.** Enable Origin Shield in the Region closest to the origin to raise the hit ratio
- **C.** A cache policy that leaves query strings out of the cache key
- **D.** Raise the default TTL for the image behavior

<details><summary>Answer and explanations</summary>

**Correct: C.** Every unique query string creates a separate cache entry when query strings are part of the cache key. Removing them lets one cached copy serve every variation.

- **A:** Invalidations remove cached objects, which lowers the hit ratio further.
- **B:** Origin Shield reduces load on the origin, but the edges still miss on every new query string.
- **D:** A longer TTL keeps each variant cached longer, but every new query string is still a miss.

**Objective:** Skill 5.3.3 — identify and remediate CloudFront caching issues.
</details>

### Q32. New subnet cannot reach on-premises

An application in a newly created private subnet cannot reach an on-premises service over Direct Connect through a transit gateway. Existing subnets in the same VPC reach it without problems. What is the most likely cause?

- **A.** The Direct Connect virtual interface's BGP session is down
- **B.** The new subnet's route table lacks the on-premises route to the transit gateway
- **C.** The transit gateway attachment needs appliance mode enabled for the new subnet's traffic
- **D.** The Direct Connect connection needs more bandwidth

<details><summary>Answer and explanations</summary>

**Correct: B.** Only the new subnet fails, so the shared path (Direct Connect, the transit gateway and on-premises routing for the VPC) must be working. A new subnet often gets the main route table or a new table that lacks the on-premises route.

- **A:** A down BGP session would break every subnet, not just the new one.
- **C:** Appliance mode keeps traffic symmetric through inspection appliances; it is not needed for basic routing.
- **D:** A bandwidth shortage causes slowness for everyone, not a complete failure for one subnet.

**Objective:** Skill 5.3.4 — identify and troubleshoot hybrid connectivity issues.
</details>

### Q33. NAT that follows new AZs

A team frequently adds subnets in new Availability Zones. It wants managed NAT for IPv4 egress that automatically covers new AZs without creating gateways or editing route tables for each AZ. What should it use?

- **A.** A NAT gateway in regional availability mode
- **B.** An egress-only internet gateway
- **C.** NAT instances in an Auto Scaling group spanning the AZs
- **D.** One zonal NAT gateway per AZ, with a route table for each AZ

<details><summary>Answer and explanations</summary>

**Correct: A.** Regional NAT gateways (launched November 2025) expand automatically into AZs where the VPC has subnets and use a single gateway ID in route tables.

- **B:** Egress-only internet gateways handle IPv6 only.
- **C:** NAT instances are self-managed, so this adds operational burden rather than removing it.
- **D:** This is the classic resilient design, but it is exactly the per-AZ work the team wants to avoid.

**Objective:** Skill 5.1.1 — configure a VPC, including NAT gateways.
</details>
