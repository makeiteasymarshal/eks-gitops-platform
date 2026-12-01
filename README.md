# EKS GitOps Platform - production-style microservices on AWS

[![ci](https://github.com/makeiteasymarshal/eks-gitops-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/makeiteasymarshal/eks-gitops-platform/actions/workflows/ci.yml)
[![terraform](https://github.com/makeiteasymarshal/eks-gitops-platform/actions/workflows/terraform.yml/badge.svg)](https://github.com/makeiteasymarshal/eks-gitops-platform/actions/workflows/terraform.yml)

A small e-commerce system (**frontend -> orders -> payments**, PostgreSQL) running on **Amazon EKS**,
built the way a platform team would build it:

| Concern | Implementation |
|---|---|
| Infrastructure as Code | Terraform - VPC, EKS 1.31, Karpenter, ECR, RDS PostgreSQL, IAM (custom + community modules) |
| Remote state | S3 (versioned, KMS, TLS-only) + DynamoDB locking |
| CI | GitHub Actions - ruff, pytest, Docker build, **Trivy** scan, **SBOM** (SPDX), push to ECR |
| Cloud auth from CI | **GitHub OIDC** -> IAM roles. Zero long-lived AWS keys |
| CD | **ArgoCD** app-of-apps (GitOps). CI only commits a new image tag |
| Progressive delivery | **Argo Rollouts** canary 25% -> 50% -> 100% with Prometheus analysis and **automatic rollback** |
| Autoscaling | HPA on pods, **Karpenter** (spot-first) on nodes |
| Secrets | AWS Secrets Manager -> **External Secrets Operator** (Pod Identity) |
| Observability | kube-prometheus-stack, RED metrics, SLO burn-rate alerts, Grafana dashboard as code |
| Policy / security | Checkov + tflint on every PR, non-root read-only containers, immutable ECR tags |

## Architecture

```mermaid
flowchart LR
  dev[Developer] -->|PR| gh[GitHub]
  gh -->|ci.yml| ci[Test, Build, Trivy, SBOM]
  ci -->|OIDC push| ecr[(Amazon ECR)]
  ci -->|commit image tag| gitops[gitops/values/dev]
  gh -->|terraform.yml| tf[Terraform plan/apply]
  tf --> aws

  subgraph aws[AWS ap-south-1]
    subgraph vpc[VPC 3 AZ]
      alb[ALB] --> fe[frontend]
      subgraph eks[EKS]
        argocd[ArgoCD] -->|sync| fe
        argocd --> ord[orders]
        argocd --> pay[payments]
        fe --> ord --> pay
        prom[Prometheus] -.->|canary analysis| rollouts[Argo Rollouts]
        karp[Karpenter] -.-> nodes[Spot / On-demand nodes]
      end
      ord --> rds[(RDS PostgreSQL)]
    end
    sm[Secrets Manager] -->|External Secrets| ord
  end
  argocd -->|watch| gitops
```

## Repository layout

```
terraform/
  bootstrap/          # one-time: state bucket, lock table, GitHub OIDC + IAM roles
  envs/dev/           # VPC, EKS, Karpenter, ECR, RDS, ArgoCD bootstrap
  modules/ecr/        # custom module: immutable, scanned, lifecycle-managed repos
  modules/rds-postgres/  # custom module: private, encrypted Postgres + Secrets Manager
apps/{frontend,orders,payments}/   # FastAPI services with /healthz, /readyz, /metrics + tests
helm/microservice/    # one generic chart: Rollout, AnalysisTemplate, HPA, PDB, ServiceMonitor, ExternalSecret, Ingress
gitops/
  argocd/platform/    # add-ons ArgoCD installs (ALB controller, ESO, Rollouts, Prometheus)
  argocd/apps/        # one Application per service
  manifests/          # Karpenter NodePool, ClusterSecretStore, SLO alerts, Grafana dashboard
  values/dev/         # per-service values - image tag is bumped by CI
.github/workflows/    # ci.yml (apps) and terraform.yml (infra)
docs/                 # runbook, canary demo, interview guide
```

## Deploy it yourself

> **Cost warning:** EKS control plane, NAT gateway, EC2 nodes and RDS are billable. Run the demo, record it, then destroy.

Prerequisites: AWS account with admin access, `aws` CLI v2, Terraform >= 1.6, `kubectl`, `helm`.

**1. Bootstrap (once, from your laptop)**
```bash
cd terraform/bootstrap
cp terraform.tfvars.example terraform.tfvars   # set github_owner
terraform init && terraform apply
terraform output github_variables
```

**2. Configure GitHub** -> *Settings -> Secrets and variables -> Actions*

| Type | Name | Value |
|---|---|---|
| Variable | `AWS_REGION` | `ap-south-1` |
| Variable | `AWS_ECR_ROLE_ARN` | from bootstrap output |
| Variable | `AWS_TF_PLAN_ROLE_ARN` | from bootstrap output |
| Variable | `AWS_TF_APPLY_ROLE_ARN` | from bootstrap output |
| Variable | `TF_STATE_BUCKET` | from bootstrap output |
| Variable | `ECR_REGISTRY` | from bootstrap output |
| Secret | `GITOPS_REPO_TOKEN` | fine-grained PAT, *Contents: read* (only while the repo is private) |

Create an Environment called **`dev`** and add yourself as a required reviewer - this is the manual approval gate for `terraform apply`.

Until these variables exist the workflows still run lint/tests/scans and simply skip the AWS steps, so the repo stays green.

**3. Provision** - push any change under `terraform/` to `main` (or run the *terraform* workflow with `apply`). About 20 minutes.

**4. Ship the apps** - run the *ci* workflow manually once. It builds all three images, pushes to ECR and commits the tags to `gitops/values/dev`. ArgoCD deploys them.

**5. Look around**
```bash
aws eks update-kubeconfig --region ap-south-1 --name eks-gitops-dev
kubectl get applications -n argocd
kubectl get ingress -n frontend          # ALB URL of the shop
kubectl port-forward -n argocd svc/argocd-server 8080:80
kubectl port-forward -n monitoring svc/kube-prometheus-stack-grafana 3000:80
```

**6. Tear down** - run the *terraform* workflow with `destroy`.

## Demos for interviews

- [Automatic canary rollback](docs/demo-canary.md) - ship a payments release with 50% errors and watch Argo Rollouts abort it.
- [Runbook](docs/runbook.md) - how alerts in this repo are triaged.
- [Interview guide (Tamil)](docs/INTERVIEW_GUIDE_TA.md) - likely questions and how this repo answers them.

## Design decisions and trade-offs

- **Terraform bootstraps, ArgoCD owns the rest.** Terraform installs only Karpenter and ArgoCD; everything inside the cluster is Git-driven, so drift is self-healed.
- **One generic Helm chart** for all services keeps conventions (probes, security context, metrics, PDB) consistent.
- **Pod Identity instead of IRSA** - simpler trust policies, no OIDC provider per cluster.
- **Single NAT gateway and single-AZ RDS in dev** to save cost - production would use one NAT per AZ and Multi-AZ.
- **Apply role uses AdministratorAccess** for simplicity - in production scope it down or add a permissions boundary.
- Checkov skips are listed with reasons in [`.checkov.yaml`](.checkov.yaml).

## Run locally

```bash
cd apps/payments && pip install -r requirements.txt -r requirements-dev.txt && pytest -q
helm template payments helm/microservice -f gitops/values/dev/payments.yaml
```

## Roadmap

- Secrets Manager rotation for the DB password
- Kyverno admission policies (signed images only, no `latest` tags)
- Cosign image signing in CI
- `prod` environment with promotion via pull request
