# Phase 14 — Hardened Kubernetes Runtime, Network Policies, Capacity, and Observability

| Field | Value |
|---|---|
| Release | D |
| Depends | Phase 13 |
| Status | `done` |
| Evidence | `backend/docs/evidence/release-d/phase-14-gate.md` |

## Objective

Deploy the signed artifact under enforced workload, network, availability, and capacity controls.

## Allowed paths

- `backend/deploy/kustomize/`
- `backend/docs/runbooks/`
- `backend/docs/evidence/release-d/`
- `backend/tests/`

## Forbidden

- Privileged/hostPath/host namespaces/unsafe capabilities
- Default-allow egress in app namespaces
- Guessed requests/limits replacing Phase 12 measurements

## Workstreams

### Policy + network + secrets

  - [x] Restricted PSS; default-deny NetworkPolicies; External Secrets; tight RBAC

### Availability + capacity

  - [x] >=2 replicas; topology; PDB; probes; measured requests/limits; HPA; pool separation

### Observability

  - [x] Logs/metrics/traces; dashboards/alerts for SLOs and backend/security/ops signals

## Deliverables

- `Kustomize base/overlays; policies; quotas; probes; HPA/PDB; secrets; dashboards`
- `backend/docs/evidence/release-d/phase-14-gate.md`

## Exit gate

- [x] Policy/manifest and network positive/negative tests pass
- [x] Scale/rollout/eviction/node-loss tests pass without unacceptable interruption

## Verify

```text
kubectl kustomize backend/deploy/kustomize/overlays/staging
pytest -q app/tests/integration -k k8s_policy
```

## Cursor prompt (copy)

```text
Execute Phase 14 only per backend/docs/implementation/phases/phase-14-k8s-runtime.md.
Respect Allowed paths and Forbidden paths.
Complete workstreams in order; check off tasks as done.
Write exit-gate evidence to backend/docs/evidence/release-d/phase-14-gate.md.
Do not start the next phase.
```

## Done when

- [x] All workstream tasks complete
- [x] Deliverables exist at listed paths
- [x] Exit gate criteria satisfied
- [x] Verify commands recorded/pass
- [x] No global stop condition triggered
