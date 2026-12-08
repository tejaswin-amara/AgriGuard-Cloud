# Pin record

| Item | Value |
| :-- | :-- |
| Pipeline bundle | `engineering-pipeline-v3_2_0.zip` |
| SHA-256 of the zip | `2dcfe292b8585db23fd68b7d49f2449fc49d6199de6bd766baf396cd09a7048c` |
| Vendored at | `skills/pipeline/`, `skills/adr-writer/` (unmodified) |
| Date | 2026-11-25 |

Verify later with `sha256sum engineering-pipeline-v3_2_0.zip`. If you update the bundle, replace the folders, run the bundle's own checks (`python skills/pipeline/scripts/smoke_tools.py` and its tests, per its README), and record the new checksum here in the same PR.

Other pins live in `.github/workflows/*.yml` (commit SHAs with the version in a comment), `backend/requirements-*.txt`, `frontend/package.json`, and [09-ADOPTION-GATE.md](09-ADOPTION-GATE.md). Docker base images are pinned by digest through Renovate (`pinDigests`) because digests could not be resolved offline.
