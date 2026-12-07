---
name: adr-writer
description: Write or review an Architecture Decision Record (ADR) for a stack, architecture or dependency decision. Use when the user asks to choose between technologies, change the core stack, record a design decision, or when an instruction contradicts an accepted ADR. Produces a Proposed ADR in docs/architecture/adr/ with measured drivers, at least three options including Do nothing, consequences and a reversal plan.
---

# ADR writer

Part of the engineering pipeline standard (`../pipeline`). Used for problem class C02.

## Procedure

1. Find the ADR directory (`docs/architecture/adr/`); read accepted ADRs first (they outrank code conventions). Next number = highest + 1.
2. Copy `templates/ADR_TEMPLATE.md` to `docs/architecture/adr/ADR-NNNN-kebab-title.md`; status **Proposed**. Never mark your own ADR Accepted.
3. Context: the problem and constraints, with evidence and numbers (measurements, SLOs, budgets). No evidence means say so.
4. Options: Do nothing plus at least two real alternatives. Judge them on measured drivers: latency, cost, operability, security, team skill, reversal cost, license (policy tier). Use trade-off prompts from system-design-primer and the OWASP cheat sheets where relevant.
5. Add a C4 context or container diagram (Mermaid or Structurizr, see `../pipeline/templates/tools/c4.md`) when structure changes.
6. State consequences, debt created and the reversal plan with estimated cost. Add a verification command or metric and a re-check date.
7. If it supersedes another ADR, link both ways and set the old one to `Superseded by ADR-NNNN` only after acceptance.
8. Flag clearly when the decision changes the core stack: the user must accept it before implementation starts.

## Never

- Change the core stack without an ADR. Hide the Do-nothing option. Invent benchmark numbers.
