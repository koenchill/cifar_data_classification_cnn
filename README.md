# CIFAR-10 Data Classification CNN

Enterprise-ready CIFAR-10 CNN project: guide-compliant ML baseline first, then production ML assurance, secure FastAPI delivery, AWS/EKS + GitOps, and operational readiness.

## Repository layout (frontend, backend, app)

```text
.
├── app/                      # ML application: everything needed to train and evaluate
│   ├── src/cifar_cnn/        # namespace package, portion 1 of 2
│   │   ├── data/             # Loaders, splits, transforms
│   │   ├── models/           # SimpleCNN, improved CNN, transfer models
│   │   ├── training/         # Train loops, checkpoints, tracking, artifact authz
│   │   ├── evaluation/       # Metrics, robustness, Grad-CAM
│   │   └── utils/            # Shared helpers (logging, seeds, IO)
│   ├── configs/              # data | model | train | experiments YAML
│   ├── scripts/              # Thin CLIs: train, evaluate, select champion, pack bundle
│   ├── tests/                # unit (ML) | integration (baseline eval, champion selection)
│   ├── notebooks/            # Exploration only (never production path)
│   ├── data/                 # Local datasets + split manifests (raw ignored)
│   ├── models/               # Guide path: app/models/cnn_model.pth (weights ignored)
│   └── artifacts/            # Local run outputs (ignored)
├── backend/                  # Serving: FastAPI service boundary and inference runtime
│   ├── src/cifar_cnn/        # namespace package, portion 2 of 2
│   │   ├── api/              # FastAPI service boundary
│   │   └── inference/        # Predict / ONNX runtime helpers, model bundle
│   ├── configs/serve/        # API runtime config (dev / prod)
│   ├── models/bundles/       # Signed, versioned model bundles served by the API
│   ├── scripts/              # Release and security tooling: docker build, SCA gate, DAST target
│   ├── tests/                # unit (bundle, ONNX, envelope) | contract | e2e | security | integration | terraform | release
│   ├── security/             # SCA allowlist
│   ├── docs/
│   │   ├── governance/       # AI RMF, RACI, risk, Zero Trust
│   │   ├── architecture/     # System context, threat model
│   │   ├── model_cards/      # Baseline / champion cards
│   │   ├── runbooks/         # Ops / incident / rollback
│   │   ├── evidence/         # Release evidence packs
│   │   └── implementation/   # Cursor-executable phase plan
│   ├── deploy/
│   │   ├── docker/           # Hardened image definition
│   │   ├── kustomize/        # K8s base + env overlays
│   │   └── argocd/           # AppProjects / Applications
│   └── infra/terraform/      # Bootstrap + env stacks / modules
├── frontend/                 # Reserved for a UI; none exists yet (see frontend/README.md)
├── .github/                  # Workflows, CODEOWNERS, templates (must stay at the repo root)
└── .cursor/rules/            # Agent structure + phase execution rules
```

Only `app/`, `backend/` and `frontend/` are project folders. The root otherwise holds files that tools require there (`pyproject.toml`,
`requirements.lock`, `Makefile`, `README.md`, `.github/`, `.gitignore`, `.pre-commit-config.yaml`).

`cifar_cnn` is a single installable package (one `pyproject.toml`, one lockfile, one image) split across `app/src` and `backend/src`
as a [PEP 420 namespace package](https://peps.python.org/pep-0420/), so imports are unchanged (`cifar_cnn.models`, `cifar_cnn.api`).
Dependencies point one way: `backend/` imports from `app/`, never the reverse. Neither `cifar_cnn/` directory has an `__init__.py`.

## Local setup (Phase 1)

Editor/runtime: **VS Code** + **Python 3.11** (guide §2). Training default is **CPU**; optional GPU builds are documented per run, not required for the guide baseline.

```bash
# Prefer Python 3.11 (required). On Windows: py -3.11 -m venv .venv
python3.11 -m venv .venv
# Windows: .venv\Scripts\activate
# Unix: source .venv/bin/activate
python -m pip install -U pip
pip install -e ".[dev]"
pre-commit install
python -c "import torch, torchvision, matplotlib; print(torch.__version__)"
```

Pinned dependencies live in `pyproject.toml`; freeze with `make lock` → `requirements.lock`.

## Student guide (Release A)

Baseline ML must match the course guide exactly. Traceability matrix:

- [`backend/docs/implementation/GUIDE_TRACEABILITY.md`](backend/docs/implementation/GUIDE_TRACEABILITY.md)
- Source text: [`backend/docs/evidence/release-a/student_guide.md`](backend/docs/evidence/release-a/student_guide.md)

## How to execute phases with Cursor

1. Open [`backend/docs/implementation/CURSOR_EXECUTION_PLAN.md`](backend/docs/implementation/CURSOR_EXECUTION_PLAN.md).
2. Run **one phase at a time** from `backend/docs/implementation/phases/`.
3. For Phases 1–5, close every applicable row in `GUIDE_TRACEABILITY.md`.
4. Do not start a phase until its **Depends** and prior **Exit gate** are satisfied.
5. Attach evidence under `backend/docs/evidence/release-*` as listed on the phase card.
6. Land work via PR best practices in [`CONTRIBUTING.md`](CONTRIBUTING.md) (`feature/*` → `dev` → `main`).

## AWS architecture

The enterprise delivery path (see [system context](backend/docs/architecture/system_context.md)). Everything in the AWS account is declared in
[`backend/infra/terraform/`](backend/infra/terraform/README.md); the cluster contents come from the Kustomize overlays in
[`backend/deploy/kustomize/`](backend/deploy/kustomize/) and are synced by Argo CD from [`backend/deploy/argocd/`](backend/deploy/argocd/). CI authenticates to AWS with
GitHub OIDC, so there are no long-lived AWS keys.

```mermaid
flowchart TB
    Dev["Developer<br/>feature/* to dev to main"]
    Client["API client"]
    IdP["OIDC identity provider<br/>issues JWTs for the API"]

    subgraph GH["GitHub"]
        Repo["Repository<br/>app, backend, deploy, infra"]
        CI["GitHub Actions<br/>lint, tests, Semgrep, Trivy, OSV"]
        Build["ci-image<br/>build, SBOM, keyless cosign signature"]
        GHCR["GHCR<br/>digest-pinned, signed image"]
        Promote["gitops-promote<br/>opens the digest promotion PR"]
    end

    subgraph AWS["AWS account (one Terraform stack per environment: dev, staging, prod)"]
        subgraph BOOT["Bootstrap and identity"]
            State["S3 Terraform state<br/>versioned, SSE-KMS, access logs<br/>DynamoDB lock table"]
            KMS["KMS keys"]
            OIDC["IAM OIDC provider and roles<br/>for GitHub Actions"]
        end

        subgraph VPC["VPC across availability zones"]
            subgraph PUB["Public subnets"]
                NAT["Internet and NAT gateways<br/>outbound only for the cluster"]
            end
            subgraph PRIV["Private subnets"]
                subgraph EKS["EKS cluster (managed node group)"]
                    Argo["Argo CD<br/>app-of-apps, Kustomize overlays"]
                    Kyv["Kyverno admission<br/>require digest, verify signature"]
                    ESO["External Secrets Operator"]
                    API["FastAPI API pods<br/>ONNX model bundle, HPA, PDB,<br/>default-deny NetworkPolicy"]
                    Obs["Prometheus rules<br/>and Grafana dashboard"]
                end
            end
        end

        SM["AWS Secrets Manager"]
        Logs["CloudWatch Logs<br/>EKS audit logs, VPC flow logs"]
        ECR["ECR repository<br/>provisioned with a lifecycle policy"]
    end

    Dev --> Repo
    Repo --> CI
    CI --> Build
    Build --> GHCR
    Build --> Promote
    Promote -.->|"digest PR"| Repo

    CI -.->|"terraform plan and apply<br/>via OIDC role"| OIDC
    OIDC -.->|provisions| VPC
    State -.- KMS

    Repo -->|"sync overlays"| Argo
    Argo --> API
    GHCR -->|"pull by digest"| API
    Kyv -.->|"admission check"| API
    SM --> ESO
    ESO -->|secrets| API
    API --> Obs
    PRIV -.->|outbound| NAT
    KMS -.->|"secrets encryption"| EKS

    EKS --> Logs
    VPC --> Logs

    Client -->|"HTTPS and JWT"| API
    Client -.->|"obtains token"| IdP
    IdP -.->|"issuer and audience checks"| API

    classDef external stroke-dasharray: 5 5,fill:#f4f4f4,stroke:#777,color:#333
    classDef compute fill:#fff3e0,stroke:#e08a00,color:#222
    classDef data fill:#e3f2fd,stroke:#1e6fb8,color:#222
    classDef net fill:#fce4ec,stroke:#c2185b,color:#222
    classDef sec fill:#e8f5e9,stroke:#2e7d32,color:#222
    classDef ci fill:#ede7f6,stroke:#6a3fb5,color:#222
    class Client,IdP,Dev external
    class API,Argo,Obs compute
    class State,GHCR,ECR,Logs data
    class NAT net
    class KMS,OIDC,Kyv,ESO,SM sec
    class Repo,CI,Build,Promote ci
```

- **Delivery path:** a merged change builds one image, publishes it to GHCR by digest and signs it with keyless cosign. `gitops-promote`
  proposes the digest in Git, Argo CD syncs it, and Kyverno refuses any pod whose image is not pinned by digest or not signed.
- **Network:** the cluster nodes live in private subnets and reach the internet only through NAT. Pods start from a default-deny
  NetworkPolicy, and only the API is opened. VPC flow logs and the EKS control-plane audit log go to CloudWatch.
- **Secrets and keys:** secrets stay in AWS Secrets Manager and are materialised by External Secrets Operator, never committed. KMS keys
  encrypt EKS secrets and the Terraform state.
- **Not wired yet:** the ECR repository is provisioned but the manifests pull from GHCR, and the manifests do not define an ingress, so how
  clients reach the API in a real cluster is still to be decided. The dashed grey boxes are outside the account.

## Deployment paths

| Path | When |
|---|---|
| Hardened Docker on one host | Local demo / portfolio / early integration |
| AWS EKS + Terraform + Argo CD | Full enterprise reference (default plan path) |

## Status

- Branch: `dev`
- Current execution target: **Phase 4** (baseline training) — Phases 0–3 complete
- Claims policy: document as *mapped to selected NIST AI RMF outcomes* — never “NIST certified”
