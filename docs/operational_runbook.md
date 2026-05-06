# Operational Runbook

## Service Health

Check API:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{"status":"ok"}
```

## Common Incidents

### Model Provider Timeout

Symptoms:

- increased latency
- failed model requests
- fallback events in logs

Actions:

1. Check provider status.
2. Route to local provider if available.
3. Lower concurrency.
4. Trigger fallback policy.
5. Review budget and retry configuration.

### Retrieval Quality Drop

Symptoms:

- poor citations
- no relevant chunks
- hallucination risk score increases

Actions:

1. Check index version.
2. Verify source freshness.
3. Re-run indexing pipeline.
4. Compare embedding version.
5. Run golden evaluation.

### Prompt Injection Alert

Symptoms:

- malicious instructions in user input or retrieved documents
- attempt to reveal system prompt
- attempt to bypass policy

Actions:

1. Block or degrade response.
2. Record audit event.
3. Review retrieved source.
4. Quarantine suspicious document.
5. Add pattern to test cases.

### Audit Store Misconfiguration

Symptoms:

- `/ready` reports `required_config.status=misconfigured`
- `required_config.detail` mentions audit store or retention settings
- audit writes fail or production store mode is not approved

Actions:

1. Check `LLMOPS_AUDIT_STORE_MODE`.
2. Verify `LLMOPS_AUDIT_RETENTION_DAYS` is greater than or equal to `LLMOPS_AUDIT_MIN_RETENTION_DAYS`.
3. If production mode requires immutability, verify the store is not `local-jsonl`.
4. Confirm KMS/encryption and access controls for the selected audit target.
5. Review `security/production_audit_store_retention.md` before making production audit claims.

## Rollback

Use GitOps rollback to previous known-good release.

```bash
git revert <bad_commit>
git push
```

GitOps controller should reconcile desired state.
