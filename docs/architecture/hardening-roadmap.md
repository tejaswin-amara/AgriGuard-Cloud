# Hardening roadmap

What was accepted for the course demo and what to do about it, ordered by value. Each item names the threat it reduces (see [threat-model-cdis.md](threat-model-cdis.md)).

| # | Improvement | Reduces | Effort | Notes |
| :-: | :-- | :-- | :-: | :-- |
| 1 | TLS from the ALB to nginx (ALB HTTPS target group with a private certificate) | T2 | M | Closes the plain HTTP hop inside the VPC |
| 2 | Dashboard login with Cognito or OIDC; per-user farm scoping | S1, E1 | L | Replaces the shared admin token and the open read endpoints |
| 3 | WAF with rate-based rules on the ALB or CloudFront | D1 | M | Replaces the per-instance in-process limiter with a shared control |
| 4 | Move device keys to a rotation scheme with expiry and an overlap window | S1 | M | Today a revoked key can work for up to 60 s on a cached instance |
| 5 | Interface endpoints (ECR, Logs, SSM) and remove the NAT | D2, D3 | M | Removes the single-AZ egress dependency; costs per endpoint per AZ |
| 6 | One NAT gateway per AZ | D3 | S | Only if egress must survive an AZ loss |
| 7 | CloudTrail trail to an encrypted bucket, plus GuardDuty | R1 | M | Audit trail for account changes |
| 8 | SSM Session Manager session logging to CloudWatch | R1, E2 | S | Records operator shell sessions |
| 9 | Customer-managed KMS keys for DynamoDB, EBS and logs | I1 | M | Key policy control and rotation evidence |
| 10 | Shard the farm GSI key | performance | M | Needed only above a few dozen devices per farm |
| 11 | Replace the heuristic alert thresholds with agronomist-reviewed rules | correctness | M | Today they are labelled heuristics for simulated data |
| 12 | Blue/green or canary deploys | availability | L | Instance refresh is enough for the demo |
| 13 | Multi-region read replica or backup copy | availability | L | Out of scope; PITR covers accidental deletion |
| 14 | AWS IoT Core ingestion with MQTT and device certificates | S1 | L | The realistic path for physical sensors |

## Definition of done for an item

Accepted ADR, implementation behind a variable or feature flag where possible, a test or drill that proves it, the threat model row updated, and the cost model updated if it adds a billed resource.
