# Canonical Architecture Design

## Source of Truth

The final baseline architecture for this repository is:

```text
architecture/cloud_native_llmops_deployment_blueprint_v2_4k.png
```

This visual is the source of truth for the project structure, roadmap, implementation boundaries, documentation, and portfolio narrative. Other diagrams and summaries should be kept consistent with it.

## Design Interpretation

The architecture is a cloud-native LLMOps deployment blueprint for secure Arabic RAG systems. It is organized around a provider-neutral cloud boundary, with AWS, Azure, and GCP represented conceptually rather than as a certification or fully deployed provider implementation.

The design has seven implementation layers:

1. Client and Access Layer
2. Application and Orchestration Layer
3. Retrieval and Knowledge Layer
4. Model Serving Layer
5. Platform and Runtime Layer
6. CI/CD and MLOps / LLMOps Layer
7. Observability, Reliability, and Governance Layer

Security controls, OWASP LLM testing, and Saudi compliance alignment are cross-cutting concerns. They are not optional add-ons.

## Required Request Flow

All user-facing AI flows should follow this path unless an exception is explicitly documented:

```text
User request
-> Gateway, WAF, TLS, auth, RBAC, rate limits, and policy checks
-> FastAPI backend and workflow orchestrator
-> Retrieval pipeline when source grounding is required
-> LLM gateway / model gateway
-> Local or approved external model provider
-> Guardrails and optional human approval
-> Response with citations, disclaimer when needed, and audit metadata
-> Logs, metrics, traces, cost, quality, and audit capture
```

## Implementation Rules Implied by the Visual

- No direct model calls outside the LLM gateway / model gateway.
- Legal, HR, compliance, and policy answers require source-grounded citations.
- External model APIs are optional and must be controlled by policy, redaction, audit logging, and documented egress.
- RAG answers must track retrieval, reranking, citation, freshness, index version, and embedding version metadata.
- High-risk actions must support human-in-the-loop approval.
- Kubernetes, Helm, GitOps, Terraform, evaluation gates, rollback, and lineage are part of the target blueprint.
- Observability must include logs, metrics, traces, OpenTelemetry, cost monitoring, model performance, drift/quality monitoring, audit logs, SLO/SLA, and disaster recovery.
- Security scope includes segmentation, least privilege, encryption, PII masking, prompt-injection defense, rate limiting, secret rotation, supply-chain security, approval workflows, and OWASP LLM testing.
- Saudi compliance language must remain alignment-oriented unless formal evidence exists.

## Status Boundary

This visual defines the target blueprint. It does not by itself prove deployment, production readiness, certification, passed evaluations, or working provider integrations. Use the labels in `IMPLEMENTATION_STATUS.md` before making portfolio or CV claims.
