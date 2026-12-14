# Phase → path ownership

| Phase | Primary write paths |
|---|---|
| 0 | `backend/docs/governance/`, `backend/docs/architecture/`, `backend/docs/evidence/release-0/` |
| 1 | `pyproject.toml`, `.pre-commit-config.yaml`, `.github/`, lockfile, governance checklists |
| 2 | `app/src/cifar_cnn/data/`, `app/configs/data/`, `app/data/splits/`, `app/tests/unit/`, data card |
| 3 | `app/src/cifar_cnn/models/`, `app/configs/model/`, model integrity tests |
| 4 | `app/src/cifar_cnn/training/`, `app/configs/train/`, `app/scripts/`, `app/artifacts/` |
| 5 | `app/src/cifar_cnn/evaluation/`, `app/models/`, gallery + guide Q evidence |
| 6 | training controls/checkpoints/tracking under `app/src/cifar_cnn/training/` |
| 7 | improved models + train-only aug; update risk register |
| 8 | evaluation metrics/robustness/Grad-CAM |
| 9 | transfer learning configs/checkpoints + champion decision |
| 10 | `backend/src/cifar_cnn/inference/`, ONNX/bundle, AI release gate |
| 11 | `backend/src/cifar_cnn/api/`, `backend/configs/serve/`, backend/security/contract tests |
| 12 | `backend/deploy/docker/`, capacity evidence |
| 13 | `backend/infra/terraform/` |
| 14 | `backend/deploy/kustomize/`, runbooks/alerts |
| 15 | `backend/deploy/argocd/`, promotion workflows |
| 16 | `app/tests/` + `backend/tests/` consolidation + `backend/docs/evidence/release-e/` |
| 17 | ORR docs, final acceptance, release package |
