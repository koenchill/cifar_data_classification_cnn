# Artifact Access Policy (Training / Eval / Release)

**Status:** Active for Release B+ training controls  
**Control:** Deny by default; fail closed on unauthorized writes

## Identities

| Identity | Purpose | Allowed write roots |
|---|---|---|
| `training` | Model fitting, checkpoints, run metrics | `app/artifacts/` |
| `eval` | Evaluation metrics and evidence copies | `app/artifacts/`, `backend/docs/evidence/` |
| `release` | Promoted model artifacts only | `app/models/`, `backend/models/`, `app/artifacts/release/` |

## Rules

1. Writes outside the workspace root are denied.
2. Path traversal (`..`) is denied.
3. Code and VCS trees (the `src`, `tests`, `scripts` and `configs` subtrees of `app/` and `backend/`, plus `frontend/`, `backend/deploy/`, `backend/infra/`, `.git/`, `.github/`; the legacy `src/` and `tests/` stay blocked too; see `BLOCKED_PREFIXES` in `cifar_cnn.training.authz`) are never writable via training APIs.
4. Checkpoint persistence must use atomic temp + replace (see `CheckpointManager`).
5. Training identity must not mutate release-promoted paths under `app/models/` and `backend/models/` (promotion is a separate `release` identity step).
6. Human operators use the same identity boundaries in CI jobs and local scripts (`--identity` / config field).

## Enforcement

Implemented in `cifar_cnn.training.authz.assert_artifact_write_allowed` and invoked before checkpoint/tracker writes.
