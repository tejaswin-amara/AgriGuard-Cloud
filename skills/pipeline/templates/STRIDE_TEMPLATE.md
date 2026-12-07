# STRIDE threat model: <feature>

- **Scope:**
- **Date / reviewer:**
- **Data classification:** <public | internal | PII | credentials | payments>

## Trust boundaries and flows

```mermaid
flowchart LR
  U[User / external input] -->|HTTPS| A[API]
  A --> D[(Database)]
  A -->|webhook| X[Third party]
```

| Boundary | Inputs crossing it (params, uploads, webhook bodies, URLs, headers) | Assets reachable |
| :-- | :-- | :-- |
| | | |

## Threats

| ID | STRIDE | Attack vector | Impact (Critical/High/Medium/Low) | Mitigation (tool or control) | Status |
| :-: | :-- | :-- | :-: | :-- | :-: |
| S1 | Spoofing | | | e.g. better-auth sessions, signed webhooks | open |
| T1 | Tampering | | | e.g. zod/Pydantic validation, integrity checks | open |
| R1 | Repudiation | | | e.g. audit log with actor and trace ID | open |
| I1 | Information disclosure | | | e.g. least-privilege queries, presidio redaction, gitleaks | open |
| D1 | Denial of service | | | e.g. rate limits, timeouts, queue back-pressure | open |
| E1 | Elevation of privilege | | | e.g. authorization checks per resource, deny by default | open |

## Agent-specific threats (if the feature involves agents, tools or MCP)

Cross-check PI-01 to PI-15 in `references/06_adoption_gate_and_license_matrix.md`: untrusted content reaching a tool, credential exposure through tool arguments, unpinned MCP servers.

## Residual risk

| Risk | Acceptance criteria | Owner | Review by |
| :-- | :-- | :-- | :-: |
