# Deployment Runbook

Region `ap-south-1`. Replace `<...>`. **Everything that changes the AWS account (`tofu apply`, `tofu destroy`, console actions) is done by a human**; CI only builds images and runs `tofu plan`.

## 0. Before the first deploy (once)

| Step | Command or action | Notes |
| :-: | :-- | :-- |
| 1 | Create an AWS budget alarm in the console, and an IAM admin user (not root) | Free-plan accounts have limited credits; see the plan review |
| 2 | Create the admin token (not in git, not in state): `aws ssm put-parameter --name /agri/admin-token --type SecureString --value "$(openssl rand -hex 24)" --region ap-south-1` | Read at boot by the instances; the same value goes into your operator shell as `ADMIN_TOKEN` |
| 3 | `cd infra/bootstrap && tofu init && tofu apply -var 'github_repo=<owner/repo>'` | Creates the GitHub OIDC provider and roles `agri-ci-plan`, `agri-ci-apply` |
| 4 | In GitHub: variables `AWS_PLAN_ROLE_ARN` and `AWS_APPLY_ROLE_ARN` (from the outputs); environments `aws-dev` and `aws-dev-apply` (add required reviewers to the latter) | No long-lived AWS keys exist anywhere |
| 5 | `cp infra/tofu/terraform.tfvars.example infra/tofu/terraform.tfvars` and edit (`alert_email` at minimum) | Confirm the SNS subscription emails afterwards |

## 1. First deployment: two phases (the ASG needs images that do not exist yet)

```bash
cd infra/tofu
tofu init && tofu fmt -check -recursive && tofu validate
tofu apply -target=aws_ecr_repository.app -var 'image_tag=bootstrap' -var 'alert_email=<you@example.com>'   # phase 1: repositories only
```

Build and push both images (the `deploy.yml` workflow does this, or by hand):

```bash
REG=<account>.dkr.ecr.ap-south-1.amazonaws.com
aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin $REG
TAG=$(git rev-parse HEAD)
docker build -f backend/Dockerfile.cloud -t $REG/agri-backend:$TAG . && docker push $REG/agri-backend:$TAG
docker build -t $REG/agri-frontend:$TAG frontend && docker push $REG/agri-frontend:$TAG
```

```bash
tofu plan  -var "image_tag=$TAG" -var 'alert_email=<you@example.com>' -out tfplan   # phase 2: review the plan
tofu apply tfplan
```

Tags are immutable in ECR, so every deploy uses a new tag (the commit SHA). Outputs: `public_url`, `asg_name`, `dashboard_url`.

## 2. Seed data and verify

```bash
export API=<public_url>/api/v1 ADMIN_TOKEN=<the token from step 2>
scripts/seed-demo.sh "$API"          # farm, two devices, writes simulator/devices.json
python simulator/sensor_sim.py --api "$API" --devices simulator/devices.json --interval 10
```

| Check | Expected |
| :-- | :-- |
| `curl -i $API/health` | 200 `healthy` |
| EC2 > Target groups | all targets `healthy` in both AZs |
| Dashboard `<public_url>/cloud` | tiles with the SIMULATED badge, live updates every 10 s |
| CloudWatch dashboard `agri-monitor-overview` | `ReadingsIngested` rising, CPU and memory visible |
| `--scenario heatwave` for a minute | HEAT_STRESS alert in the UI |

## 3. Scale test

Run Locust from a separate in-region generator (see the test plan), then watch the ASG activity history. For a visible demo, apply with `-var scale_requests_per_target=20` and restore afterwards.

## 4. Roll out and roll back

Roll out: push a new tag, `tofu apply -var image_tag=<new>`; the ASG performs a rolling instance refresh (50% healthy, 120 s warm-up). Roll back: apply the previous tag. The base repo's `rollback.md` runbook gains the instance-refresh steps (see `docs/runbooks/cdis-operations.md`).

## 5. Teardown (stops the cost)

```bash
cd infra/tofu && tofu destroy -var "image_tag=$TAG" -var 'alert_email=<you@example.com>'
```

Confirm in the console: no NAT gateway, no Elastic IP, no load balancer, no instances. Tables, images and logs are destroyed with the stack; export screenshots first. `infra/bootstrap` stays unless you also destroy it. Run the destroy after every demo day.

## 6. Troubleshooting

| Symptom | Check |
| :-- | :-- |
| Targets unhealthy | `sg-app` allows 80 from `sg-alb`; open a Session Manager shell, `docker ps`, `docker logs backend`, `/var/log/agri-bootstrap.log` |
| Instances never become healthy after phase 2 | Images for that tag exist in ECR; NAT route present (`rt-app`); instance role can read the SSM parameter |
| `ImagePull` or login errors | NAT or endpoints for ECR; role has `ecr:GetAuthorizationToken` |
| 503 on ingest | Role has DynamoDB access; table names match; gateway endpoint route present |
| No custom metrics | Log line is valid JSON with `_aws`; log group `/agri/backend` exists; the `awslogs` driver is used |
| 401 on admin calls | `ADMIN_TOKEN` matches the SSM value; the token is read at boot, so refresh instances after changing it |
| ASG not scaling | Policy attached; warm-up and cooldown; `asg_max` |
