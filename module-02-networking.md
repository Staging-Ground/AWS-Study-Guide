# Module 2 — Networking

**Covers:** `[SAA heavy]` + `[CloudOps heavy]` · **Est. time:** 6–8 hrs
**Diagrams:**
- [VPC Anatomy & Routing](https://lucid.app/lucidchart/0fb22c89-f031-4a58-88d2-b7dddeaa4887/edit)
- [Connectivity Options Compared](https://lucid.app/lucidchart/62d66962-1b29-4100-a109-f31dd667abdc/edit)

**Abbreviations:** CIDR = Classless Inter-Domain Routing · IGW = Internet Gateway · VGW = Virtual Private Gateway · TGW = Transit Gateway · DX = Direct Connect · NACL = network ACL · ENI = elastic network interface · OAC = Origin Access Control

> **Your largest module.** It's also the one where "I've used this before" is most misleading — most people who've built a VPC in the console have never had to explain *why* a subnet is public, and that's exactly what gets tested.

---

## 1. VPC fundamentals

A VPC is a logically isolated network in one Region, defined by a CIDR block. Everything else is a consequence of routing.

### Addressing

- **VPC CIDR:** /16 to /28. Cannot be changed after creation, though you can *add* secondary CIDR blocks.
- **Subnets** carve up the VPC CIDR. Each subnet lives in **exactly one AZ**.
- **AWS reserves 5 IPs in every subnet:** network address, VPC router, DNS, future use, broadcast. A `/24` gives you **251** usable addresses, not 256. This shows up as an arithmetic question.
- **Subnet CIDRs cannot overlap within one VPC.** Separate VPCs can use overlapping CIDRs, but that prevents ordinary routed connectivity between them.

### Overlapping CIDRs

Overlap means two address ranges share **any** IPs; the ranges do not have to be identical. A `10.0.0.0/16` range overlaps `10.0.1.0/24`, for example.

- Within a VPC, AWS prevents overlapping subnet CIDRs. Across separate VPCs or between a VPC and an on-premises network, overlap is possible because each network is configured independently.
- **VPC peering and Transit Gateway** need unambiguous routing and do not support overlapping VPC CIDRs for the connected routes.
- **PrivateLink** avoids routing between the provider and consumer networks, making it the usual fit when exposing a specific service to consumers with overlapping ranges.
- If full routed connectivity is required, options include readdressing one network or using a **private NAT Gateway** to translate addresses. These are different requirements from exposing one service through PrivateLink.

Availability Zones do not change CIDR overlap: subnets in different AZs of the same VPC still cannot overlap; separate VPCs can overlap even when they are in different AZs or accounts.

**Preventing overlap: Amazon VPC IP Address Manager (IPAM).** IPAM lets you define hierarchical address pools (organization → Region → environment), share them across the organization, and allocate non-overlapping CIDRs automatically when VPCs are created, with tracking of what is used. It replaces the allocation spreadsheet nobody keeps current. It is on the SOA-C03 in-scope list.

**Running out of addresses:** a subnet's CIDR cannot be changed after creation. When a subnet is too small (a common CloudFormation or Auto Scaling failure: "insufficient free IP addresses"), add a **secondary CIDR block** to the VPC and create new, larger subnets.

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
| `10.0.0.0/16` | `local` | Intra-VPC. **Always present and cannot be deleted**; specialized middlebox routing is an exception to the usual path |
| `0.0.0.0/0` | `igw-xxx` | Makes the subnet public |
| `0.0.0.0/0` | `nat-xxx` | Outbound-only internet for a private subnet |
| `::/0` | `eigw-xxx` | Outbound-only **IPv6** internet (egress-only internet gateway) |
| `pl-xxxxxx` (S3 prefix list) | `vpce-xxx` | Gateway endpoint |
| `192.168.0.0/16` | `vgw-xxx` / `tgw-xxx` | On-premises via VPN/DX/TGW |

**Longest-prefix match:** when multiple destination routes match, the most specific prefix wins (`/32` beats `/24`, which beats `0.0.0.0/0`). The `local` route cannot be deleted, but AWS supports more-specific routes for specific middlebox designs, such as routing between subnets through an appliance. Those routes must match the entire destination subnet CIDR and use a supported appliance target. See [AWS middlebox routing](https://docs.aws.amazon.com/vpc/latest/userguide/route-table-options.html#route-tables-appliance-routing). This is an advanced exception, not a way to route overlapping VPC CIDRs to a peer.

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

**Critical:** a standard (**zonal**) NAT Gateway is **AZ-scoped and not automatically redundant across AZs**. One per AZ avoids a single-AZ dependency and cross-AZ traffic to a shared gateway, but adds hourly gateway charges. Whether it is cheaper depends on traffic volume and the relevant NAT processing and cross-AZ transfer charges; do not assume one layout is always least expensive.

**Regional NAT gateways (November 2025).** A NAT gateway created in *regional* availability mode automatically expands into every AZ where the VPC has workloads and contracts when they leave. One gateway ID serves route tables in every AZ, and **no public subnet is needed** to host it. What to know:

- It can take **up to 60 minutes** to expand into a new AZ; until then, that AZ's traffic is processed in another AZ.
- It does **not support private NAT**. Use zonal NAT gateways for private (overlapping-network) NAT.
- Zonal remains the default mode. Most SAA-C03 questions predate the feature and assume one zonal gateway per AZ; SOA-C03 lists NAT gateways in scope and may expect you to know both modes.

### IPv6 egress: the egress-only internet gateway

IPv6 addresses are globally unique, so there is **no NAT for IPv6 internet access**. An **egress-only internet gateway** is the IPv6 equivalent of "outbound only": instances can start connections to the internet and receive the responses, but connections started from the internet are blocked. Route `::/0` to it from the private subnets.

| Need | Use |
|---|---|
| IPv4 outbound only, private subnet | NAT gateway |
| IPv6 outbound only, private subnet | **Egress-only internet gateway** |
| Inbound and outbound (IPv4 or IPv6) | Internet gateway |

The trap: routing `::/0` to an ordinary internet gateway and assuming the subnet is private because the instances have no public IPv4 address. Their IPv6 addresses are still reachable from the internet unless security groups block it.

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

2. **PrivateLink avoids routing between overlapping CIDRs** because the consumer gets an ENI in its own VPC. It is the usual answer when exposing a specific service; if the requirement is full routed connectivity, consider readdressing or a private NAT Gateway instead.

3. **Direct Connect is not encrypted by default.** It's private, which is not the same as encrypted. "Private *and* encrypted" → run an IPsec VPN over the DX connection. And a single DX circuit is a single point of failure — "consistent performance *and* high availability" wants two DX connections or DX with VPN failover.

**Provisioning time is a discriminator too.** DX takes weeks. If a scenario says "as quickly as possible" for hybrid connectivity, it's VPN — often as an interim step while DX is provisioned.

### Sharing networks across accounts: AWS RAM

**AWS Resource Access Manager (RAM)** shares resources with other accounts, an OU or the whole organization, so you do not have to rebuild them in every account. Network resources commonly shared:

- **Subnets (VPC sharing):** participant accounts launch their own instances, databases and load balancers into the owner's subnets, while the owner keeps control of the VPC, route tables and gateways. Each account still owns and pays for its own resources.
- **Transit gateways:** other accounts attach their VPCs to a central transit gateway.
- **Route 53 Resolver rules, prefix lists and IPAM pools.**

The tell: "a central networking account must let other accounts use its subnets or transit gateway" → **RAM**. An IAM policy in one account cannot grant other accounts use of its resources; the resource must be shared.

### Transit gateway operations

- **Route tables segment traffic.** Associate each attachment with a route table and choose which attachments propagate routes into it. To keep development away from production while both reach shared services, give each environment its own route table and leave out the routes it must not have.
- **Appliance mode.** With stateful firewalls in an inspection VPC spread across AZs, enable **appliance mode** on that attachment so both directions of a flow use the same AZ. Without it, return traffic can hit a different appliance that has no record of the session, and flows fail intermittently.

### Remote users: AWS Client VPN

**Client VPN** is a managed, OpenVPN-based service that connects **individual users' devices** to a VPC (and onward to on-premises networks), authenticating through Active Directory, SAML or certificates. Site-to-Site VPN connects **networks**. "Remote employees need secure access to VPC resources from their laptops" → Client VPN.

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

### Resolver query logging and DNS Firewall

- **Route 53 Resolver query logging** records DNS queries and responses for selected VPCs, including queries that use inbound or outbound Resolver endpoints. Send logs to CloudWatch Logs, S3, or Firehose. Use the requested name, record type, response code, and source VPC/instance to investigate resolution failures. Resolver caching means repeated requests served from cache are not necessarily logged as new queries. See [Resolver query logging](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resolver-query-logs.html).
- **Route 53 Resolver DNS Firewall** filters outbound DNS queries from VPCs using rule groups and domain lists. It can allow, block, or alert on domain matches; it is DNS-layer control, not an HTTP content filter like WAF. See [Resolver DNS Firewall](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resolver-dns-firewall.html).

Use query logs to investigate what names workloads requested; use DNS Firewall when the requirement is to control which domains workloads can resolve. A firewall rule does not replace query logging.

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

## 7. Operational network troubleshooting

For CloudOps questions, work from the failing path rather than jumping to a redesign:

- **Cannot reach a destination:** verify the subnet route table, the target route, security-group rules, stateless NACL return rules, and whether the resource has the required public or private address.
- **Intermittent or unexplained traffic:** use **VPC Flow Logs** to inspect accepted/rejected traffic, then correlate with security-group/NACL and route configuration. Flow Logs record network metadata; they do not capture packet contents.
- **Network path works but requests still fail:** inspect the relevant ELB access, WAF web ACL, CloudFront, or container logs to distinguish target, rule, cache, and application errors (see Module 9).
- **DNS resolution failure:** check the record and routing policy, VPC DNS settings, and Route 53 Resolver path. For hybrid DNS, verify the Resolver endpoint/rules and connectivity.
- **Hybrid or private connectivity failure:** check VPN tunnel/BGP status or Direct Connect virtual-interface status, propagated and static routes on both sides, return paths, security controls, and MTU where relevant. Use reachability analysis for configuration paths and CloudWatch network-monitoring metrics to distinguish path availability/latency symptoms from VPC Flow Log rejects.
- **Internet-user latency vs. hybrid-path issues:** use CloudWatch Internet Monitor for internet-facing application experience; for hybrid paths, correlate Site-to-Site VPN or Direct Connect CloudWatch metrics/alarms with VPC Flow Logs and Resolver query logs. A metric identifies a path symptom, not necessarily the misconfigured route or security rule.
- **Private AWS service access:** confirm the endpoint exists in the needed VPC/subnets, its route or security group is correct, and its endpoint policy allows the operation.
- **Find the blocking component without sending traffic:** **VPC Reachability Analyzer** analyzes the configuration path between a source and a destination (instances, ENIs, gateways, peering, transit gateways) and names the route table, security group or NACL that blocks it. Flow logs need real traffic and only show accept or reject. **Network Access Analyzer** is the related tool for finding paths that *should not* exist across many resources, for example "nothing in the PCI VPC is reachable from the internet."
- **Stateful inspection drops some flows:** if traffic passes through firewalls in an inspection VPC behind a transit gateway, check that **appliance mode** is enabled on that attachment.
- **CloudFront serves stale or unexpected content:** check cache behavior, TTL, origin response/headers, and invalidate the affected paths when appropriate.

Do not treat a successful ping or an open security-group rule as proof that the full application path works; verify DNS, routing, network controls, listener/target health, and application response.

## 8. Discriminators — quick recall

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
| Expose one service to a VPC with overlapping CIDRs | **PrivateLink** |
| Full connectivity between overlapping networks | **Readdressing** or a **private NAT Gateway**, depending on constraints |
| IPv6 instances need outbound-only internet | **Egress-only internet gateway** |
| Managed NAT that follows workloads into new AZs | **Regional NAT gateway** |
| Allocate non-overlapping CIDRs across the organization | **VPC IPAM** |
| Other accounts launch resources into a central VPC's subnets | **AWS RAM (VPC sharing)** |
| Which component blocks this path? (no test traffic) | **VPC Reachability Analyzer** |
| Laptops of remote employees to the VPC | **Client VPN** |
| Stateful firewalls behind a TGW drop return traffic | **TGW appliance mode** |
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

## 9. Scenario drills

---

**Q1.** EC2 instances in a private subnet can make outbound HTTPS requests, but a new application receiving inbound traffic on port 8080 from a peered VPC gets no response. The security group allows inbound 8080 from the peer CIDR. What is the most likely cause?

- **A.** VPC peering does not support custom ports
- **B.** The instances need Elastic IP addresses
- **C.** The security group is missing an outbound rule for the response traffic
- **D.** The subnet's network ACL does not allow outbound traffic on ephemeral ports

<details><summary>Answer</summary>

**D.** NACLs are stateless, so the response leaving on an ephemeral port (1024–65535) needs its own explicit outbound allow rule.

- **A** — peering is protocol- and port-agnostic; it's a routing construct.
- **B** — Elastic IPs are for internet reachability. Peered VPC traffic uses private addressing.
- **C** — security groups are stateful; return traffic for an allowed inbound connection is automatically permitted. No outbound rule is needed.

**Pattern:** "one direction works, the other doesn't" is a stateless/NACL signature, every time.
</details>

---

**Q2.** A company has 40 VPCs across three Regions that all need to communicate with each other and with an on-premises data center. What is the most scalable and manageable solution?

- **A.** A separate Site-to-Site VPN from each VPC to on-premises
- **B.** A Transit Gateway per Region, with inter-Region TGW peering, and a Direct Connect attachment
- **C.** PrivateLink endpoints in each VPC
- **D.** VPC peering between every pair of VPCs

<details><summary>Answer</summary>

**B.** Transit Gateway gives transitive hub-and-spoke routing, TGW peering extends it across Regions, and one DX attachment serves all connected VPCs.

- **A** — 40 VPNs is an operational nightmare and still doesn't give VPC-to-VPC connectivity.
- **C** — PrivateLink exposes individual services one-way; it isn't general network connectivity.
- **D** — 40 VPCs would need 780 peering connections, and peering isn't transitive, so on-prem traffic couldn't route through anyway.

**Pattern:** count the VPCs. Beyond a handful, peering is always the wrong answer.
</details>

---

**Q3.** A SaaS provider must expose an internal application to hundreds of customer VPCs. Several customers use CIDR ranges that overlap with each other and with the provider's VPC. What should be used?

- **A.** AWS PrivateLink with an endpoint service backed by a Network Load Balancer
- **B.** Transit Gateway with customer attachments
- **C.** Site-to-Site VPN to each customer
- **D.** VPC peering with each customer

<details><summary>Answer</summary>

**A.** PrivateLink performs no routing between the networks — the consumer gets an ENI in their own subnet — so overlapping CIDRs are irrelevant. It's also the intended pattern for one-to-many service exposure.

- **C** — VPNs are also routing-based, plus hundreds of tunnels is unmanageable.
- **B** and **D** — both are routing-based and **prohibit overlapping CIDRs**. The overlap detail in the question exists specifically to eliminate them.

**Pattern:** overlapping CIDRs eliminate ordinary peering/TGW routing. Choose PrivateLink for service exposure; full network connectivity requires readdressing or address translation.
</details>

---

**Q4.** A financial services company needs hybrid connectivity with consistent low latency for a data replication workload, and the traffic must be encrypted in transit. The design must survive the loss of a single connection. What should be implemented?

- **A.** Direct Connect with CloudFront in front of it
- **B.** A Site-to-Site VPN over the internet
- **C.** Two Direct Connect connections at different DX locations, with IPsec VPN running over them
- **D.** A single Direct Connect connection

<details><summary>Answer</summary>

**C.** DX provides consistent latency, two connections at different locations remove the single point of failure, and running IPsec over DX supplies the encryption DX lacks natively.

- **A** — CloudFront is a content delivery network for end users; it has nothing to do with hybrid replication traffic.
- **B** — encrypted and resilient-ish, but internet-dependent latency fails the "consistent low latency" requirement.
- **D** — satisfies latency, but a single circuit fails the resilience requirement and isn't encrypted.

**Pattern:** the question stacks three requirements. Check each answer against all three — the trap options satisfy two.
</details>

---

**Q5.** A company wants `example.com` (the zone apex) to resolve to an Application Load Balancer. What record type should be used?

- **A.** An Alias record pointing to the ALB
- **B.** A CNAME record pointing to the ALB's DNS name
- **C.** An NS record delegating to the ALB
- **D.** An A record with the ALB's IP addresses

<details><summary>Answer</summary>

**A.** Alias records can be created at the zone apex, resolve natively to AWS resources, and cost nothing to query.

- **B** — DNS does not permit a CNAME at the zone apex. This is a protocol-level restriction, not an AWS one.
- **C** — NS records delegate a zone to name servers, which is unrelated.
- **D** — an ALB's IP addresses are dynamic and change without notice. Hardcoding them breaks.

**Pattern:** "zone apex" or "naked domain" plus an AWS resource → Alias. No exceptions.
</details>

---

**Q6.** A media company must ensure that content is only served to users in specific countries due to licensing agreements. Which Route 53 routing policy is appropriate?

- **A.** Weighted routing
- **B.** Latency-based routing
- **C.** Geolocation routing
- **D.** Multivalue answer routing

<details><summary>Answer</summary>

**C.** Geolocation routes on the user's physical location, which is what a licensing restriction actually requires. It also lets you define a default record for unmatched locations.

- **A** — weighted splits traffic by proportion with no geographic awareness.
- **B** — latency optimizes speed and could easily route a European user to a US Region, violating the license.
- **D** — multivalue returns random healthy records, also with no geographic logic.

**Pattern:** compliance and licensing → geolocation. Performance → latency. The two are constantly swapped as distractors.
</details>

---

**Q7.** An online multiplayer game uses UDP and requires static IP addresses that customers can allowlist in their corporate firewalls, plus fast failover between Regions. What should be recommended?

- **A.** Route 53 latency-based routing
- **B.** Amazon CloudFront with a custom origin
- **C.** An Application Load Balancer in each Region
- **D.** AWS Global Accelerator

<details><summary>Answer</summary>

**D.** Global Accelerator provides two static anycast IPs, supports UDP, routes over the AWS backbone, and fails over between Regions in seconds.

- **A** — Route 53 provides no static IPs and failover is bounded by DNS TTL and client caching, which is far slower than the requirement implies.
- **B** — CloudFront is HTTP/HTTPS only and would not carry UDP game traffic.
- **C** — ALBs are layer 7 HTTP/HTTPS, don't support UDP, and don't offer static IPs. (An NLB gives static IPs but not cross-Region routing.)

**Pattern:** "static IP" plus "UDP" is Global Accelerator's signature, and it eliminates CloudFront and ALB immediately.
</details>

---

**Q8.** Instances in private subnets across three AZs need internet access and must retain it if one AZ fails. Billing data shows that cross-AZ transfer to a single NAT Gateway costs more than adding two gateways, and the team wants a managed solution. What should be deployed?

- **A.** An Internet Gateway route added to each private subnet's route table
- **B.** One NAT Gateway in a public subnet in each AZ, with each private subnet's route table pointing to the gateway in its own AZ
- **C.** One NAT Gateway in a public subnet in one AZ, with all private route tables pointing to it
- **D.** A NAT instance in each AZ using a t3.micro

<details><summary>Answer</summary>

**B.** The stated traffic makes per-AZ gateways the lower-cost option, and they remove the single-AZ dependency. NAT Gateway is managed, so it also avoids the maintenance and scaling work of NAT instances.

- **A** — adding an IGW route makes the subnet public by definition. Instances without public IPs still couldn't reach the internet, and those that had them would be exposed.
- **C** — it has fewer hourly gateway charges, but the stated cross-AZ costs are higher and losing the gateway's AZ cuts internet access for the other subnets.
- **D** — NAT instances add patching, scaling, and HA burden, contradicting the managed-solution requirement, and a t3.micro would bottleneck.

**Pattern:** compare actual traffic and hourly charges; per-AZ gateways are not automatically cheaper, but they are the right fit when cross-AZ charges outweigh the added gateway cost and AZ-level resilience is required.
</details>

**Q9.** VPC A (`10.0.0.0/16`) and VPC B (`10.0.0.0/16`) belong to two merged companies. An engineer creates a peering connection between them and plans to add a route in VPC A for `10.0.5.0/24` pointing to the peering connection, reasoning that longest-prefix match will send that range to VPC B. What happens?

- **A.** It fails twice over: the peering connection cannot be established between overlapping CIDRs, and a route more specific than `local` can only point to an appliance target (NAT gateway, ENI or Gateway Load Balancer endpoint) inside the same VPC
- **B.** It works only if the peering connection has DNS resolution enabled
- **C.** It works: the `/24` route wins over the `local` `/16` route by longest-prefix match
- **D.** It works only after a VPC B route for `10.0.5.0/24` back to VPC A is also added

<details><summary>Answer</summary>

**A.** AWS rejects peering between VPCs with overlapping CIDRs. Even within a single VPC, routes more specific than `local` are allowed only to insert in-VPC middleboxes, and the destination must match a subnet CIDR exactly. No target points outside the VPC.

- **B** — DNS resolution over peering resolves names; it cannot create a peering between overlapping ranges.
- **C** — Longest-prefix match is real, which is what makes this tempting. But the routing exception exists only for in-VPC appliances, and the peering cannot exist in the first place.
- **D** — Return routes matter for working peering, but this peering is never established.

**Pattern:** overlapping CIDRs cannot be routed around. For service exposure use PrivateLink; for full connectivity, readdress or use a private NAT gateway.

**Objective:** SAA-C03 Task 1.2 / SOA-C03 Skill 5.3.1 — VPC routing and connectivity.
</details>

---

## 10. Before you move on — self-check

- [ ] What single fact makes a subnet public?
- [ ] Three conditions for an instance to be internet-reachable
- [ ] How many usable IPs in a `/24` subnet, and why?
- [ ] Stateful vs. stateless — which is which, and what symptom does each produce?
- [ ] Which two services get gateway endpoints? What do all the others use?
- [ ] Why can't peering be used as a transit hub?
- [ ] When do overlapping CIDRs point to PrivateLink, and when might a private NAT Gateway or readdressing be needed?
- [ ] Is Direct Connect encrypted? What do you add if it must be?
- [ ] Alias vs. CNAME at the zone apex
- [ ] Latency vs. geolocation routing — which requirement selects which?
- [ ] Route 53 Resolver query logging vs. DNS Firewall — what does each do?
- [ ] How does an IPv6-only private subnet get outbound-only internet access? Why not an internet gateway?
- [ ] Zonal vs. regional NAT gateway — what changes, and what does regional mode not support?
- [ ] What does AWS RAM let another account do with your subnets or transit gateway?
- [ ] Reachability Analyzer vs. Flow Logs vs. Network Access Analyzer
- [ ] Client VPN vs. Site-to-Site VPN — who connects to what?
- [ ] What problem does transit gateway appliance mode solve?
- [ ] Which signals help troubleshoot internet-user experience versus a VPN/Direct Connect path?
- [ ] CloudFront vs. Global Accelerator — two deciding factors

---

**Next:** Module 3 — Compute (EC2 families and purchase options, ASG, containers, Lambda).
