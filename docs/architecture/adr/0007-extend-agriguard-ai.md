# ADR-0007: Build on AgriGuard-AI instead of starting from scratch

- **Status:** Proposed
- **Date:** 2026-11-25
- **Deciders:** Tejaswin Amara, Sai Ram Pragnay Murikipudi, Namish Aditya Vallala (review: Divya Priya Degala)
- **Supersedes:** none

## Context

The team already owns AgriGuard-AI (MIT): FastAPI, React, PostgreSQL, Docker, CI, runbooks and a risk engine. The course grades cloud infrastructure, not a web stack. The repo also has known issues: relative `/api` path without an Nginx proxy, a Biome CI failure (formatter set to spaces while the code uses tabs, plus three React hook-dependency errors), a **frontend build that no longer passes on `main`** (a merged Dependabot bump moved Tailwind to v4 while the config and CSS use v3 syntax), heavy ML dependencies, and no auth.

## Decision drivers (with measurements)

| Driver | Target / measured value |
| :-- | :-- |
| Time to first deployed health endpoint | Within week 1 |
| Reused assets | Routers, settings, health route, badges, CI, runbooks, risk engine |
| Image size | Deployed image excludes torch and ChromaDB (measure with dive before and after the split) |
| Archetype | After the requirements split the gate detects web-api, not data-ml |

## Considered options

| Option | Pros | Cons | Reversal cost |
| :-- | :-- | :-- | :-- |
| Do nothing (submit AgriGuard-AI unchanged) | No work | Does not meet Project 14 | n/a |
| A: Extend AgriGuard-AI in this repository, on a branch | Fast start, working CI and docs, provenance model | Inherited debt, scope creep toward ML | Low: fork is separate |
| B: Scaffold fresh with full-stack-fastapi-template (MIT) | Clean, auth included | Rebuild UI and CI, lose provenance and risk engine | Medium |

## Decision outcome

Chosen: **A**, in this repository on branch `cdis/cloud-platform`, merged through reviewed pull requests. A fork is an equivalent fallback if the 1M1B submission on `main` must stay frozen. The ML stack is excluded from the deployed image.

## Consequences

- Positive: earlier first deploy; consistent docs and rules.
- Negative / debt created: Sprint 0 spent on base-issue fixes; cloud code must stay isolated in its own folders so merges never touch the original application.
- Follow-ups: set CODEOWNERS to real handles; record the PR URL in the README.

## Reversal plan

Close the PR and delete the branch; nothing on `main` changes. If the base proves too heavy, scaffold option B and port the three reused modules.

## Verification

`python skills/pipeline/scripts/detect_archetype.py .` reports web-api; image size recorded; CI green at end of Sprint 0.
