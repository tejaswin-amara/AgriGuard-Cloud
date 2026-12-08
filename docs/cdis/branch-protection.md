# Branch protection and repository settings

Settings to apply on this repository (or on the fork, if you use one) (GitHub UI or `gh api`); none of this lives in files.

| Setting | Value |
| :-- | :-- |
| Default branch | `main`, protected |
| Require a pull request | yes, at least 1 approval from someone other than the author |
| Require status checks | `gate`, `cloud-tests / backend`, `cloud-tests / frontend`, `infra / validate`, plus the base repo's checks you keep |
| Require branches up to date | yes |
| Require conversation resolution | yes |
| Restrict force pushes and deletions | yes |
| Require signed commits | optional |
| Environments | `aws-dev` (no reviewers), `aws-dev-apply` (required reviewers: two team members) |
| Repository variables | `AWS_PLAN_ROLE_ARN`, `AWS_APPLY_ROLE_ARN` |
| Secrets | none for AWS (OIDC); do not add access keys |
| Dependabot | disable version updates (Renovate replaces it); keep security alerts |
| Secret scanning and push protection | enable |
| Workflow permissions | read-only by default |
