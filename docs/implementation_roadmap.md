# Implementation Roadmap

## Current Smartest Priority

Use `docs/architecture_gap_analysis.md` as the current execution map. The reproducibility baseline, role-gated Admin/RAG UI, API contract aliases including `question_ar`, minimal Qdrant-backed RAG path, response contract, local tamper-evident audit persistence, sanitized auth-decision audit events, source freshness controls, documented production audit-store path, demo admin protection, baseline OIDC/JWT validation, local Keycloak OIDC demo evidence, 6-case Arabic demo evaluation gates, report export, semantic-hash and optional sentence-transformers embedding adapters, embedding benchmark reports, deployment manifest validation, Docker Compose smoke proof, local kind Kubernetes runtime proof, portfolio evidence pack, API observability wiring, supply-chain evidence with local Docker image inspection, and image pinning checks now exist. The immediate priority is to strengthen release security evidence:

1. Install Syft/Trivy/Cosign in a dedicated toolchain environment and capture completed scan/SBOM/signature-discovery artifacts.
2. Install optional sentence-transformers in a dedicated environment and capture model artifact/checksum evidence if dependency footprint is acceptable.
3. Capture a short demo video from the evidence pack and UI.
4. Add organization-managed IdP setup notes for Entra ID/Okta if needed.
5. Implement a production immutable audit backend when production deployment becomes the priority.

## Phase 0 — Repository Foundation

- Finalize README and architecture docs.
- Add implementation status and claims ledger.
- Add agent instructions.
- Add local Docker Compose.

## Phase 1 — Working API Scaffold

- Implement FastAPI health endpoint.
- Implement chat endpoint with deterministic mock provider.
- Add audit event ID.
- Add structured logs.
- Add basic tests.

## Phase 2 — RAG Pipeline

- Add document loader.
- Add chunking.
- Add embedding adapter.
- Add Qdrant indexing.
- Add retrieval endpoint.
- Add citation builder.
- Add RAG quality tests.

## Phase 3 — Model Gateway

- Add local provider adapter.
- Add external provider interface.
- Add provider routing.
- Add fallback.
- Add cost/quota tracking.
- Add model/prompt version metadata.

## Phase 4 — Guardrails and Security

- Add PII masking.
- Add prompt-injection detection.
- Add tool-use policy.
- Add OWASP LLM tests.
- Add network policies and secret management examples.

## Phase 5 — LLMOps Evaluation

- Add golden dataset.
- Add retrieval/citation/answer-quality scoring.
- Add evaluation CLI.
- Add CI gate.
- Add evaluation report template.

## Phase 6 — Cloud-Native Runtime

- Add Kubernetes manifests.
- Add Helm chart.
- Add GitOps app.
- Add autoscaling and resource policies.
- Add OpenTelemetry collector.

## Phase 7 — Portfolio Evidence

- Add screenshots.
- Add demo video.
- Add run logs.
- Add evaluation report.
- Add deployment evidence if available.
