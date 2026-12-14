# Phase 15 — Argo CD GitOps, Environment Promotion, and Drift Control

| Field | Value |
|---|---|
| Release | D |
| Depends | Phase 14 |
| Status | `done` |
| Evidence | `backend/docs/evidence/release-d/phase-15-gate.md` |

## Objective

Make Git the desired-state source and Argo CD the only routine reconciler.

## Allowed paths

- `backend/deploy/argocd/`
- `backend/deploy/kustomize/`
- `.github/workflows/`
- `backend/docs/runbooks/`
- `backend/docs/evidence/release-d/`
- `backend/tests/`

## Forbidden

- CI holding cluster-admin or directly applying production manifests
- Unsigned/tag-only images in production desired state

## Workstreams

### Repo model + Argo security

  - [x] Desired-state isolation; digest pinning; OIDC SSO; AppProjects; deny exec/override/delete

### Promotion + reconciliation + admission

  - [x] CI proposes digest; staging auto; prod approved; prune/self-heal; signed-image admission

## Deliverables

- `Argo apps/projects; promotion workflow; admission policies; drift/rollback tests`
- `backend/docs/evidence/release-d/phase-15-gate.md`

## Exit gate

- [x] Promotion traces complete; unauthorized actions denied; rollback succeeds
- [x] Release D complete

## Verify

```text
Document promotion dry-run evidence under backend/docs/evidence/release-d/
```

## Cursor prompt (copy)

```text
Execute Phase 15 only per backend/docs/implementation/phases/phase-15-argocd-gitops.md.
Respect Allowed paths and Forbidden paths.
Complete workstreams in order; check off tasks as done.
Write exit-gate evidence to backend/docs/evidence/release-d/phase-15-gate.md.
Do not start the next phase.
```

## Done when

- [x] All workstream tasks complete
- [x] Deliverables exist at listed paths
- [x] Exit gate criteria satisfied
- [x] Verify commands recorded/pass
- [x] No global stop condition triggered
