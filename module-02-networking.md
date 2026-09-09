# Module 2 — Networking

**Covers:** `[SAA heavy]` + `[CCP light]` · **Est. time:** 6–8 hrs
**Diagrams:**
- [VPC Anatomy & Routing](https://lucid.app/lucidchart/0fb22c89-f031-4a58-88d2-b7dddeaa4887/edit)
- [Connectivity Options Compared](https://lucid.app/lucidchart/62d66962-1b29-4100-a109-f31dd667abdc/edit)

> **Your largest module.** It's also the one where "I've used this before" is most misleading — most people who've built a VPC in the console have never had to explain *why* a subnet is public, and that's exactly what gets tested.

---

## 1. VPC fundamentals

A VPC is a logically isolated network in one Region, defined by a CIDR block. Everything else is a consequence of routing.

### Addressing

- **VPC CIDR:** /16 to /28. Cannot be changed after creation, though you can *add* secondary CIDR blocks.
- **Subnets** carve up the VPC CIDR. Each subnet lives in **exactly one AZ**.
- **AWS reserves 5 IPs in every subnet:** network address, VPC router, DNS, future use, broadcast. A `/24` gives you **251** usable addresses, not 256. This shows up as an arithmetic question.
- **Subnet CIDRs cannot overlap**, and this constraint propagates — peered VPCs can't have overlapping CIDRs either.

### The most important definition in this module

**A subnet is "public" if and only if its route table has a route to an Internet Gateway.** There is no checkbox. There is no attribute. It is entirely a routing fact.

Three things must all be true for an instance to be reachable from the internet:
1. It's in a subnet whose route table routes `0.0.0.0/0` to an IGW
2. It has a **public or Elastic IP**
3. Its **security group and NACL** allow the traffic

Miss any one and it fails. Exam scenarios describe the symptom and expect you to name the missing piece.

### Route tables

| Destination | Target | Meaning |
|---|---|---|
| `10.0.0.0/16` | `local` | Intra-VPC. **Always present, cannot be deleted or overridden** |
| `0.0.0.0/0` | `igw-xxx` | Makes the subnet public |
| `0.0.0.0/0` | `nat-xxx` | Outbound-only internet for a private subnet |
| `pl-xxxxxx` (S3 prefix list) | `vpce-xxx` | Gateway endpoint |
| `192.168.0.0/16` | `vgw-xxx` / `tgw-xxx` | On-premises via VPN/DX/TGW |

**Most specific route wins.** A `/32` beats a `/24` beats `0.0.0.0/0`.

### NAT Gateway vs. NAT instance

| | NAT Gateway | NAT instance |
|---|---|---|
| Management | Fully managed | You patch and manage an EC2 instance |
| Availability | Redundant **within one AZ** | Single instance; you build HA yourself |
| Bandwidth | Scales to 100 Gbps | Limited by instance type |
| Security groups | **Cannot** attach one | Can |
| Port forwarding / bastion | Not supported | Supported |
| Source/dest check | N/A | **Must be disabled** |

NAT Gateway is the default right answer. NAT instance only wins when the question needs port forwarding, a bastion, or a security group on the NAT itself.

**Critical:** a NAT Gateway is **AZ-scoped and not automatically redundant across AZs**. One per AZ is both the resilient design and (per Module 10) the cheaper one.

---

## 2. Security groups vs. NACLs

| | Security Group | Network ACL |
|---|---|---|
| Level | ENI / instance | Subnet |
| **State** | **Stateful** — return traffic auto-allowed | **Stateless** — must explicitly allow return traffic |
| Rules | **Allow only** | **Allow and Deny** |
| Evaluation | All rules together; any match allows | **Rule number order, lowest match wins**, then stop |
| Default | Denies all inbound, allows all outbound | Default NACL allows all; custom NACL denies all |

### The two discriminators that matter

**Statefulness is the tell.** If a scenario says outbound requests succeed but responses never arrive, or that you had to open ephemeral ports (1024–65535), it's a **NACL** problem. Security groups never require that.

**Deny capability is the other tell.** "Block a specific malicious IP range" → **NACL**, because security groups have no deny rules. You can't block anything with a security group; you can only fail to allow it.

**Security groups can reference other security groups** as a source. This is the clean answer for "allow the web tier to reach the app tier" — reference the web tier's SG rather than hardcoding CIDRs.

---

## 3. VPC endpoints

Private connectivity to AWS services without traversing the internet.

| | Gateway endpoint | Interface endpoint (PrivateLink) |
|---|---|---|
| Services | **Only S3 and DynamoDB** | Most AWS services, plus partner and your own services |
| Mechanism | **Route table entry** (prefix list) | **ENI with a private IP** in your subnet |
| Cost | **Free** | Hourly per AZ **plus** per GB |
| Security | Endpoint policy | Endpoint policy **plus security group** |
| Cross-Region / on-prem | No | **Yes** — reachable over DX/VPN |

**The exam's favorite pair:** "reduce cost of S3 access from private subnets" → **gateway endpoint** (free). "Access a service privately from on-premises over Direct Connect" → **interface endpoint** (gateway endpoints can't be reached from on-prem).

---

## 4. Connecting VPCs and networks

Work through the [comparison diagram](https://lucid.app/lucidchart/62d66962-1b29-4100-a109-f31dd667abdc/edit) alongside this.

| Option | Transitive? | Overlapping CIDRs? | Use when |
|---|---|---|---|
| **VPC Peering** | **No** | Not allowed | Small, fixed number of VPCs |
| **Transit Gateway** | **Yes** | Not allowed | Many VPCs, or VPCs + on-prem, needing segmentation |
| **PrivateLink** | N/A (no routing) | **Allowed** | Expose one service to many consumers |
| **Site-to-Site VPN** | via VGW/TGW | Not allowed | Encrypted hybrid, fast to stand up |
| **Direct Connect** | via VGW/TGW | Not allowed | Consistent latency, high sustained throughput |

### The three things most often tested

1. **Peering is not transitive.** A↔B and B↔C does *not* give A↔C. With *n* VPCs you need *n(n−1)/2* connections — the number grows fast, which is the setup for the Transit Gateway answer. Peering also can't be used as a transit hub for on-prem traffic.

2. **PrivateLink tolerates overlapping CIDRs** because no routing occurs — the consumer just gets an ENI. If a question mentions overlapping address space between a provider and consumer, PrivateLink is the answer and peering/TGW are eliminated on the spot.

3. **Direct Connect is not encrypted by default.** It's private, which is not the same as encrypted. "Private *and* encrypted" → run an IPsec VPN over the DX connection. And a single DX circuit is a single point of failure — "consistent performance *and* high availability" wants two DX connections or DX with VPN failover.

**Provisioning time is a discriminator too.** DX takes weeks. If a scenario says "as quickly as possible" for hybrid connectivity, it's VPN — often as an interim step while DX is provisioned.

---

## 5. Route 53

### Record types

- **A** → IPv4, **AAAA** → IPv6, **CNAME** → another domain name, **NS**, **MX**, **TXT**
- **Alias** → an AWS resource (ALB, CloudFront, S3 website, API Gateway)

**Alias vs. CNAME** is a guaranteed question:

| | Alias | CNAME |
|---|---|---|
| Zone apex (`example.com`) | **Yes** | **No** — this is the whole point |
| Cost | Free queries | Charged |
| Target | AWS resources only | Any domain name |
| Health checks | Native integration | No |

**You cannot create a CNAME at the zone apex.** So "point example.com at an ALB" → **Alias record**, always.

### Routing policies

| Policy | Routes based on | Signal phrase |
|---|---|---|
| **Simple** | One record, no logic | Single resource |
| **Weighted** | Assigned proportions | "send 10% to the new version", A/B testing, canary |
| **Latency** | Lowest network latency to the Region | "best performance for global users" |
| **Failover** | Primary health, else secondary | "active-passive DR", "static maintenance page" |
| **Geolocation** | The user's **location** | "comply with content licensing", "serve in local language" |
| **Geoproximity** | Location **plus a bias** you tune | "shift more traffic to a Region" |
| **Multivalue Answer** | Up to 8 healthy records at random | "simple health-aware distribution without a load balancer" |

**Latency vs. Geolocation** is the classic confusion. Latency optimizes *performance* and may route a user to a distant Region if it's faster. Geolocation optimizes *where the user is* and is what compliance and licensing scenarios want. Read for whether the requirement is speed or jurisdiction.

**Health checks** can monitor an endpoint, another health check (calculated), or a CloudWatch alarm. Failover routing is useless without them.

---

## 6. CloudFront and Global Accelerator

**CloudFront** — CDN caching at edge locations. Key facts:
- **Origin Access Control (OAC)** restricts an S3 bucket so it's reachable *only* through CloudFront
- **Signed URLs** (one file) vs. **signed cookies** (multiple files)
- Cache behaviors route path patterns to different origins
- Supports custom SSL via ACM — **the certificate must be in `us-east-1`** for CloudFront
- Geo-restriction blocks by country

**Global Accelerator** — two anycast static IPs, routes over the AWS backbone to the nearest healthy endpoint.

| Use CloudFront when | Use Global Accelerator when |
|---|---|
| Cacheable HTTP/HTTPS content | **TCP/UDP**, non-HTTP protocols |
| Static assets, video, web pages | Gaming, IoT, VoIP |
| — | You need **static IP addresses** for allowlisting |
| — | Fast regional failover for a dynamic application |

"Static IP addresses" and "non-HTTP" both point at Global Accelerator. "Cache," "static content," and "reduce origin load" point at CloudFront.

---

## 7. Discriminators — quick recall

| If the scenario says… | The answer is… |
|---|---|
| Outbound works, responses never arrive | **NACL** (stateless) |
| Block a specific malicious IP | **NACL** (SGs can't deny) |
| Allow web tier to reach app tier | SG **referencing** the other SG |
| Instance in private subnet needs internet | **NAT Gateway** in the same AZ |
| NAT needs port forwarding or a bastion role | **NAT instance** |
| Cheapest private S3 access | **Gateway endpoint** |
| Private service access from on-premises | **Interface endpoint** |
| Dozens of VPCs plus on-prem | **Transit Gateway** |
| Two VPCs, overlapping CIDRs | **PrivateLink** |
| Hybrid connectivity, needed this week | **Site-to-Site VPN** |
| Consistent latency, high throughput | **Direct Connect** |
| Private *and* encrypted hybrid | **VPN over Direct Connect** |
| Point the zone apex at an ALB | **Alias record** |
| Send 5% of traffic to a new version | **Weighted routing** |
| Best performance for global users | **Latency routing** |
| Content licensing by country | **Geolocation routing** |
| Static IPs for firewall allowlisting | **Global Accelerator** |
| Reduce origin load for static assets | **CloudFront** |

---

## 8. Scenario drills

---

**Q1.** EC2 instances in a private subnet can make outbound HTTPS requests, but a new application receiving inbound traffic on port 8080 from a peered VPC gets no response. The security group allows inbound 8080 from the peer CIDR. What is the most likely cause?

- **A.** The security group is missing an outbound rule for the response traffic
- **B.** The subnet's network ACL does not allow outbound traffic on ephemeral ports
- **C.** The instances need Elastic IP addresses
- **D.** VPC peering does not support custom ports

<details><summary>Answer</summary>

**B.** NACLs are stateless, so the response leaving on an ephemeral port (1024–65535) needs its own explicit outbound allow rule.

- **A** — security groups are stateful; return traffic for an allowed inbound connection is automatically permitted. No outbound rule is needed.
- **C** — Elastic IPs are for internet reachability. Peered VPC traffic uses private addressing.
- **D** — peering is protocol- and port-agnostic; it's a routing construct.

**Pattern:** "one direction works, the other doesn't" is a stateless/NACL signature, every time.
</details>

---

**Q2.** A company has 40 VPCs across three Regions that all need to communicate with each other and with an on-premises data center. What is the most scalable and manageable solution?

- **A.** VPC peering between every pair of VPCs
- **B.** A Transit Gateway per Region, with inter-Region TGW peering, and a Direct Connect attachment
- **C.** A separate Site-to-Site VPN from each VPC to on-premises
- **D.** PrivateLink endpoints in each VPC

<details><summary>Answer</summary>

**B.** Transit Gateway gives transitive hub-and-spoke routing, TGW peering extends it across Regions, and one DX attachment serves all connected VPCs.

- **A** — 40 VPCs would need 780 peering connections, and peering isn't transitive, so on-prem traffic couldn't route through anyway.
- **C** — 40 VPNs is an operational nightmare and still doesn't give VPC-to-VPC connectivity.
- **D** — PrivateLink exposes individual services one-way; it isn't general network connectivity.

**Pattern:** count the VPCs. Beyond a handful, peering is always the wrong answer.
</details>

---

**Q3.** A SaaS provider must expose an internal application to hundreds of customer VPCs. Several customers use CIDR ranges that overlap with each other and with the provider's VPC. What should be used?

- **A.** VPC peering with each customer
- **B.** Transit Gateway with customer attachments
- **C.** AWS PrivateLink with an endpoint service backed by a Network Load Balancer
- **D.** Site-to-Site VPN to each customer

<details><summary>Answer</summary>

**C.** PrivateLink performs no routing between the networks — the consumer gets an ENI in their own subnet — so overlapping CIDRs are irrelevant. It's also the intended pattern for one-to-many service exposure.

- **A** and **B** — both are routing-based and **prohibit overlapping CIDRs**. The overlap detail in the question exists specifically to eliminate them.
- **D** — VPNs are also routing-based, plus hundreds of tunnels is unmanageable.

**Pattern:** "overlapping CIDRs" is a one-word elimination of peering, TGW, and VPN.
</details>

---

**Q4.** A financial services company needs hybrid connectivity with consistent low latency for a data replication workload, and the traffic must be encrypted in transit. The design must survive the loss of a single connection. What should be implemented?

- **A.** A single Direct Connect connection
- **B.** A Site-to-Site VPN over the internet
- **C.** Two Direct Connect connections at different DX locations, with IPsec VPN running over them
- **D.** Direct Connect with CloudFront in front of it

<details><summary>Answer</summary>

**C.** DX provides consistent latency, two connections at different locations remove the single point of failure, and running IPsec over DX supplies the encryption DX lacks natively.

- **A** — satisfies latency, but a single circuit fails the resilience requirement and isn't encrypted.
- **B** — encrypted and resilient-ish, but internet-dependent latency fails the "consistent low latency" requirement.
- **D** — CloudFront is a content delivery network for end users; it has nothing to do with hybrid replication traffic.

**Pattern:** the question stacks three requirements. Check each answer against all three — the trap options satisfy two.
</details>

---

**Q5.** A company wants `example.com` (the zone apex) to resolve to an Application Load Balancer. What record type should be used?

- **A.** A CNAME record pointing to the ALB's DNS name
- **B.** An Alias record pointing to the ALB
- **C.** An A record with the ALB's IP addresses
- **D.** An NS record delegating to the ALB

<details><summary>Answer</summary>

**B.** Alias records can be created at the zone apex, resolve natively to AWS resources, and cost nothing to query.

- **A** — DNS does not permit a CNAME at the zone apex. This is a protocol-level restriction, not an AWS one.
- **C** — an ALB's IP addresses are dynamic and change without notice. Hardcoding them breaks.
- **D** — NS records delegate a zone to name servers, which is unrelated.

**Pattern:** "zone apex" or "naked domain" plus an AWS resource → Alias. No exceptions.
</details>

---

**Q6.** A media company must ensure that content is only served to users in specific countries due to licensing agreements. Which Route 53 routing policy is appropriate?

- **A.** Latency-based routing
- **B.** Weighted routing
- **C.** Geolocation routing
- **D.** Multivalue answer routing

<details><summary>Answer</summary>

**C.** Geolocation routes on the user's physical location, which is what a licensing restriction actually requires. It also lets you define a default record for unmatched locations.

- **A** — latency optimizes speed and could easily route a European user to a US Region, violating the license.
- **B** — weighted splits traffic by proportion with no geographic awareness.
- **D** — multivalue returns random healthy records, also with no geographic logic.

**Pattern:** compliance and licensing → geolocation. Performance → latency. The two are constantly swapped as distractors.
</details>

---

**Q7.** An online multiplayer game uses UDP and requires static IP addresses that customers can allowlist in their corporate firewalls, plus fast failover between Regions. What should be recommended?

- **A.** Amazon CloudFront with a custom origin
- **B.** AWS Global Accelerator
- **C.** Route 53 latency-based routing
- **D.** An Application Load Balancer in each Region

<details><summary>Answer</summary>

**B.** Global Accelerator provides two static anycast IPs, supports UDP, routes over the AWS backbone, and fails over between Regions in seconds.

- **A** — CloudFront is HTTP/HTTPS only and would not carry UDP game traffic.
- **C** — Route 53 provides no static IPs and failover is bounded by DNS TTL and client caching, which is far slower than the requirement implies.
- **D** — ALBs are layer 7 HTTP/HTTPS, don't support UDP, and don't offer static IPs. (An NLB gives static IPs but not cross-Region routing.)

**Pattern:** "static IP" plus "UDP" is Global Accelerator's signature, and it eliminates CloudFront and ALB immediately.
</details>

---

**Q8.** Instances in a private subnet must download OS updates from the internet, and the solution must minimize both cost and management overhead while remaining available if one AZ fails. The VPC spans three AZs. What should be deployed?

- **A.** One NAT Gateway in a public subnet in one AZ, with all private route tables pointing to it
- **B.** One NAT Gateway in a public subnet in each AZ, with each private subnet's route table pointing to the gateway in its own AZ
- **C.** A NAT instance in each AZ using a t3.micro
- **D.** An Internet Gateway route added to each private subnet's route table

<details><summary>Answer</summary>

**B.** One NAT Gateway per AZ eliminates cross-AZ data transfer charges, removes the single-AZ dependency, and is fully managed.

- **A** — cheaper on paper (one gateway), but every byte from the other two AZs incurs cross-AZ transfer in both directions, and losing that AZ cuts internet access for everything.
- **C** — NAT instances add patching, scaling, and HA burden, contradicting "minimize management overhead," and a t3.micro would bottleneck.
- **D** — adding an IGW route makes the subnet public by definition. Instances without public IPs still couldn't reach the internet, and those that had them would be exposed.

**Pattern:** this is your original practice question. Cost and reliability point the same direction here, which is why it's such a clean exam item.
</details>

---

## 9. Before you move on — self-check

- [ ] What single fact makes a subnet public?
- [ ] Three conditions for an instance to be internet-reachable
- [ ] How many usable IPs in a `/24` subnet, and why?
- [ ] Stateful vs. stateless — which is which, and what symptom does each produce?
- [ ] Which two services get gateway endpoints? What do all the others use?
- [ ] Why can't peering be used as a transit hub?
- [ ] Which connectivity option tolerates overlapping CIDRs, and why?
- [ ] Is Direct Connect encrypted? What do you add if it must be?
- [ ] Alias vs. CNAME at the zone apex
- [ ] Latency vs. geolocation routing — which requirement selects which?
- [ ] CloudFront vs. Global Accelerator — two deciding factors

---

**Next:** Module 3 — Compute (EC2 families and purchase options, ASG, containers, Lambda).
