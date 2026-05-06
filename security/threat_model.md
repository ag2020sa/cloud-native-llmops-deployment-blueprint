# Threat Model

## System Scope

Secure Arabic RAG / LLMOps platform deployed on cloud-native infrastructure.

## Assets

- source documents
- vector index
- metadata store
- prompts
- model outputs
- audit logs
- user/session data
- provider API keys
- Kubernetes secrets
- deployment artifacts

## Threats

| Threat | Impact | Mitigation |
|---|---|---|
| Prompt injection | policy bypass, data leakage | detection, guardrails, tool-use validation |
| Indirect prompt injection | malicious retrieved content | document sanitization, retrieval filtering |
| PII leakage | privacy incident | redaction, logging policy, data minimization |
| Unsupported legal answer | business risk | source-grounded answers, citations, refusal |
| Insecure tool use | unauthorized action | approval workflow, role checks |
| Provider outage | service degradation | fallback, local provider, circuit breaker |
| Cost spike | budget issue | quotas, rate limits, cost monitoring |
| Stale source | incorrect answer | source freshness check, index versioning |
| Supply chain issue | compromise | SBOM, scanning, image signing |
| Secret exposure | account compromise | secret manager, rotation, no secrets in repo |
| Audit tampering or premature deletion | loss of evidence, regulatory risk | append-only target, immutable retention, restricted read/write access |

## Trust Boundaries

- Client to API gateway
- API gateway to application services
- Application to model gateway
- Application to private data services
- Model gateway to external providers
- CI/CD to cluster
- Cluster to observability platform
