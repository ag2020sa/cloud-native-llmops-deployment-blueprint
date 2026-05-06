# Production Audit Store and Retention

This document defines the production audit-store target for the LLMOps blueprint and the current local tamper-evident audit baseline. It is not a claim that immutable production audit storage is implemented.

## Current Demo State

The current API writes audit events to local hash-chain JSONL through `src/llmops_rag/security/audit.py`.

Each new local record includes:

- `audit_record_version=hash-chain-v1`;
- monotonic `sequence`;
- `previous_hash`;
- `event_hash`;
- the wrapped audit `event`.

The local verifier is exposed through `GET /v1/audit/events/verify` and `make audit-verify`.

Evidence:

- `src/llmops_rag/security/audit.py`
- `src/llmops_rag/api/audit.py`
- `scripts/verify_audit_log.py`
- `tests/test_audit_hash_chain.py`
- `tests/test_health.py`

Boundaries:

- Hash-chain JSONL is a local/demo tamper-evident persistence mechanism.
- Local hash-chain verification can detect record modification, sequence breaks, and hash-chain mismatch.
- Local files are not immutable or write-once-read-many.
- Local files do not satisfy production retention, legal hold, centralized access control, or disaster recovery requirements.

## Production Target

Production audit events should be written to an append-only or immutable store, for example:

- object storage with write-once-read-many controls;
- append-only database table with restricted update/delete permissions;
- managed audit log service;
- SIEM pipeline with immutable retention controls;
- cloud-native log archive with KMS encryption and lifecycle policy.

The chosen target must support:

- append-only writes;
- encryption in transit and at rest;
- KMS-managed keys;
- tenant-aware access controls;
- retention policy enforcement;
- legal hold support when required;
- integrity checks or tamper-evidence;
- export to SIEM/security monitoring;
- backup and disaster recovery evidence.

## Required Event Fields

Every AI workflow audit event should include:

| Field | Purpose |
|---|---|
| `audit_event_id` | Stable lookup and incident reference. |
| `timestamp` | UTC event time. |
| `request_id` | Request traceability. |
| `correlation_id` | Cross-service traceability. |
| `tenant_id` | Tenant scoping. |
| `user_id_hash` | Pseudonymous user accountability. |
| `route` / `action` | What was attempted. |
| `policy_decision` | Allow, deny, block, escalate, or human review. |
| `model_provider` / `model_name` | Model routing traceability. |
| `prompt_version` | Prompt lineage. |
| `index_version` | Retrieval lineage. |
| `citation_count` | Source-grounding evidence. |
| `safety` | Guardrail and redaction outcomes. |

Avoid raw prompts, raw personal data, authorization headers, API keys, full JWT payloads, and raw retrieved sensitive content unless a formally approved evidence policy requires it.

Auth-decision audit events should include sanitized authorization evidence:

| Field | Purpose |
|---|---|
| `event_type=auth_decision` | Distinguishes RBAC/OIDC decisions from AI workflow events. |
| `decision` | `allow` or `deny`. |
| `reason_code` | Machine-readable reason, such as `required_role_missing`. |
| `route` / `method` | Protected surface being accessed. |
| `required_role` | Role needed for the protected operation. |
| `granted_roles` | Roles derived from demo API key or OIDC token claims. |
| `user_id_hash` | Pseudonymous user traceability without raw identifier leakage. |
| `token_jti_hash` | Optional pseudonymous token traceability when `jti` exists. |

Never store raw access tokens, API keys, authorization headers, full JWT payloads, or raw token `jti` values.

## Retention Policy

Retention must be explicit per organization and data classification.

Suggested default for this blueprint:

| Setting | Demo Default | Production Guidance |
|---|---:|---|
| `LLMOPS_AUDIT_RETENTION_DAYS` | `90` | Set according to legal, HR, security, and organizational policy. |
| `LLMOPS_AUDIT_MIN_RETENTION_DAYS` | `30` | Production should generally be higher for regulated evidence. |
| `LLMOPS_AUDIT_IMMUTABLE_REQUIRED` | `false` | Must be `true` before claiming immutable production audit storage. |
| `LLMOPS_AUDIT_STORE_MODE` | `hash-chain-jsonl` | Production should use an approved append-only/immutable target. |

## Local Integrity Verification

Run the local verifier:

```bash
make audit-verify
```

Or call the API:

```bash
curl http://localhost:8000/v1/audit/events/verify
```

Expected result for a clean local log is `status=ok`. Older unwrapped JSONL records are reported as warnings so existing demo logs can be migrated without being falsely marked as tampered. Modified hash-chain records return `status=tampered`, and the append path refuses to write to a tampered log.

## Read Access

Audit event reads must be restricted by:

- role, such as `security_admin`;
- tenant;
- investigation purpose;
- least privilege;
- query logging;
- rate limits;
- no bulk export unless approved.

## Operational Checks

Before production claims, readiness or deployment checks should verify:

- audit store mode is not `local-jsonl` or local-only `hash-chain-jsonl`;
- immutable storage is enabled when required;
- retention is greater than or equal to policy minimum;
- KMS/encryption configuration exists;
- write path is healthy;
- denied writes fail closed for high-risk workflows;
- audit read access is protected by production auth.

## Acceptance Criteria Before Production Claim

The project must not claim production audit readiness until evidence exists for:

- append-only or immutable store implementation;
- tested write and read paths;
- retention policy enforcement;
- tamper-evidence or immutability proof;
- tenant-scoped audit reads;
- security-admin authorization checks;
- no sensitive token/key leakage in audit events;
- backup/restore or export evidence;
- operational runbook for audit incidents.
