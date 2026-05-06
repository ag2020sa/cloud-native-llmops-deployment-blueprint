# Cloud-Native LLMOps Deployment Blueprint

**Production-style reference architecture and portfolio-ready implementation scaffold for Secure Arabic RAG / LLMOps systems.**

This repository is designed as a portfolio-grade technical project for demonstrating how to deploy, operate, secure, evaluate, and observe LLM/RAG applications in cloud-native environments. It is intentionally structured to support regulated Saudi enterprise use cases such as HR compliance, policy search, cybersecurity knowledge assistants, and Arabic-first source-grounded AI workflows.

![Cloud-Native LLMOps Deployment Blueprint](architecture/cloud_native_llmops_deployment_blueprint_v2_4k.png)

## Executive Summary

This project demonstrates a full LLMOps architecture across seven layers:

1. **Client & Access Layer** — Web, mobile, admin console, internal clients, HTTPS/TLS, API Gateway, WAF, RBAC/SSO.
2. **Application & Orchestration Layer** — FastAPI, agent/workflow orchestrator, prompt management, session manager, model router, LLM gateway, guardrails, human approval.
3. **Retrieval & Knowledge Layer** — document parsing, indexing, embeddings, query rewriting, hybrid search, retriever, reranker, citations, Qdrant, PostgreSQL, Redis, RAG quality controls.
4. **Model Serving Layer** — local serving through vLLM/Ollama/TGI patterns, external provider adapters, model registry, evaluation sandbox, canary/shadow deployment.
5. **Platform & Runtime Layer** — Kubernetes, namespaces, CPU/GPU node pools, autoscaling, service mesh, secrets, configs, persistent volumes.
6. **CI/CD & LLMOps Layer** — Git, CI, Docker build, scanning, SBOM, signing, Helm, GitOps, Terraform, evaluation gates, rollback, lineage.
7. **Observability, Reliability & Governance Layer** — logs, metrics, traces, OpenTelemetry, cost, model performance, drift/quality monitoring, incident response, audit logs, SLO/SLA, backup.

Cross-cutting controls include network policies, IAM, encryption, PII masking, prompt-injection defense, rate limiting, secret rotation, supply chain security, approval workflows, OWASP LLM risk testing, and Saudi compliance alignment.

## Repository Status

This repository is a **blueprint + implementation scaffold**. It is not a claim of production deployment, regulatory certification, or government compliance approval.

Use status labels precisely:

| Status | Meaning |
|---|---|
| `blueprint` | Architecture designed and documented. |
| `scaffolded` | Code/manifests/configs exist as starter files. |
| `implemented` | Feature has working code. |
| `tested` | Automated tests exist and pass. |
| `validated` | Evaluation results or operational evidence exist. |
| `deployed` | Running infrastructure evidence exists. |

## Recommended Portfolio Positioning

Use this project to support roles such as:

- Generative AI Engineer
- Secure AI Engineer
- RAG Engineer
- LLMOps / MLOps Engineer
- AI Solutions Engineer
- AI Platform Engineer, application/platform side
- AI Governance / Responsible AI Engineer

Suggested CV bullet:

> Designed a cloud-native LLMOps deployment blueprint for secure Arabic RAG systems, covering Kubernetes runtime, LLM gateway, retrieval quality controls, GitOps, CI/CD evaluation gates, OpenTelemetry observability, AI security testing, and Saudi compliance alignment.

## Quick Start, Local Scaffold

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
make test
make run
```

Local API:

```bash
curl http://localhost:8000/health
```

Admin/RAG UI:

```bash
open http://localhost:8000/ui/
```

The UI provides an Arabic RAG workspace, citations, retrieval/model trace metadata, readiness status, evaluation gate execution, and audit-event lookup.

Docker Compose:

```bash
docker compose up --build
```

Docker Compose smoke proof:

```bash
make docker-smoke
```

The smoke script starts the API with Qdrant, Redis, and PostgreSQL, checks `/health` and `/ready`, indexes a demo Arabic policy document through the protected admin route, runs a RAG query, and executes the baseline evaluation endpoint. This is local runtime evidence, not production deployment evidence.

Kubernetes local runtime proof:

```bash
make k8s-proof
```

The current baseline has been validated on a local kind cluster. The generated report captures rendered manifests, cluster context, Ready pods for the API, Redis, PostgreSQL, and Qdrant, services, endpoints, and `/ready` dependency status. See `deployment/reports/k8s_runtime_proof.md`. This is local Kubernetes evidence, not managed cloud deployment evidence.

Portfolio evidence pack:

```bash
make evidence-pack
```

The evidence pack writes `portfolio/evidence_pack/evidence_pack.md`, `portfolio/evidence_pack/evidence_pack.json`, and, when Chrome is available, `portfolio/evidence_pack/admin_ui_k8s.png`. It checks `/health`, `/ready`, `/v1/auth/session`, `/v1/audit/events/verify`, `/ui/`, and a canonical Arabic RAG query using `question_ar`.

Observability smoke:

```bash
curl -H "X-Correlation-ID: demo-corr-001" http://localhost:8000/health
curl http://localhost:8000/metrics
```

The API emits `X-Request-ID` and `X-Correlation-ID` response headers, structured JSON request logs, Prometheus-style HTTP/RAG/LLM metrics, and lightweight internal span timings for RAG and model-gateway steps.

Production auth upgrade path:

- Current local admin protection uses a demo `X-Admin-API-Key`.
- Baseline OIDC/JWT validation is implemented behind `LLMOPS_AUTH_MODE=oidc`, with issuer/audience/expiry/algorithm checks, JWKS support, claim-to-principal mapping, and admin role enforcement.
- Protected-route allow/deny decisions are written as sanitized audit events without raw tokens, API keys, authorization headers, or JWT payloads.
- The UI includes Bearer token entry, session/role display, and role-gated admin controls.
- Local Keycloak demo configuration evidence is available through `docker-compose.keycloak.yml`, `configs/keycloak/llmops-demo-realm.json`, and `make oidc-demo-evidence`.
- Real organization-managed IdP setup evidence is still required before making a production SSO deployment claim.
- See `security/production_auth_oidc_rbac.md` and `security/keycloak_oidc_demo.md`.

Production audit-store boundary:

- Current audit persistence uses local tamper-evident hash-chain JSONL for demo mode.
- Production audit storage should use an approved append-only or immutable target with explicit retention policy.
- `/ready` includes a required-config check for audit store mode and retention settings.
- See `security/production_audit_store_retention.md`.

Local audit integrity check:

```bash
make audit-verify
```

Evaluation evidence:

- The current demo golden set includes 6 Arabic cases backed by a synthetic source manifest.
- Covered themes include HR grounding, PII handling, model gateway routing, evaluation gates, readiness dependencies, source freshness, and audit retention.
- See `docs/evaluation_evidence.md`.

Source freshness:

- RAG responses include `retrieval_trace.source_freshness_status`.
- Retrieval quality includes per-source freshness details.
- Demo sources are marked `demo`; production sources should provide `retrieved_at` or `published_at`.
- Regulated HR/legal/compliance queries with `stale`, `unknown`, or `mixed` source freshness are escalated to human review instead of receiving a decisive generated answer.

Source intake:

- Source manifests carry `source_id`, `document_title`, `document_type`, `jurisdiction`, `language`, `published_at`, `retrieved_at`, `source_version`, `checksum`, `classification`, and `retention_policy`.
- Admin users can upload Markdown/Text source documents through `/v1/admin/documents/upload`; the same validated metadata, checksum, chunking, and indexing path is used after parsing.
- PDF and DOCX parser adapters are implemented as optional adapters through `pypdf` and `python-docx`; install `requirements-optional.txt` to enable them.
- Indexing computes and validates source checksums before chunking.
- Chunk metadata carries source checksum, classification, retention policy, version, and freshness fields into retrieval/citation traces.
- Current source-intake evidence is synthetic demo evidence, not validation of official legal sources.

Human review workflow:

- Escalated requests create a pending item in the local human review queue.
- Admin users can list and update review items through `/v1/human-review`.
- `LLMOPS_HUMAN_REVIEW_STORE_MODE=auto` uses PostgreSQL when available and falls back to local JSON for lightweight demo mode.
- `/ready` reports the active human review backend as `human_review_store`.
- The Admin UI includes a basic pending-review panel. This is portfolio workflow evidence, not a production case-management system.

Optional local embedding adapter:

- Default local mode uses `semantic-hash` for light, deterministic smoke tests.
- Optional `sentence-transformers` embeddings are available through `requirements-optional.txt`.
- Embedding retrieval benchmark evidence can be generated with `make embedding-benchmark`.
- See `docs/local_model_adapters.md` and `configs/model_registry.yaml`.

Supply-chain evidence:

```bash
make supply-chain
```

The supply-chain report includes dependency inventory, artifact hashes, Docker Compose image inventory, Docker image inspection for the local API image, and conditional Syft, Trivy, and Cosign execution when those tools are installed. It does not claim production image scanning or signing unless the matching tool evidence reports `status=completed`.

## Architecture Artifacts

- Canonical final visual: `architecture/cloud_native_llmops_deployment_blueprint_v2_4k.png`
- Secondary visual: `architecture/cloud_native_llmops_deployment_blueprint_v2.png`
- Canonical design reference: `architecture/canonical_design.md`
- Architecture gap analysis: `docs/architecture_gap_analysis.md`
- Architecture overview: `architecture/architecture_overview.md`
- Layer reference: `architecture/layer_reference.md`
- Request flow: `architecture/request_flow.md`
- Mermaid reference: `architecture/mermaid_cloud_native_llmops.mmd`
- Architecture decision records: `architecture/adrs/`

## Implementation Areas

| Area | Path |
|---|---|
| FastAPI application scaffold | `src/llmops_rag/` |
| Model gateway | `src/llmops_rag/llm_gateway/` |
| RAG pipeline | `src/llmops_rag/rag/` |
| Security controls | `src/llmops_rag/security/` |
| Evaluation runner | `src/llmops_rag/evals/` |
| Telemetry hooks | `src/llmops_rag/telemetry/` |
| Kubernetes manifests | `k8s/` |
| Helm chart | `helm/llmops-rag/` |
| GitOps examples | `gitops/argocd/` |
| Terraform scaffold | `infra/terraform/` |
| CI/CD workflows | `.github/workflows/` |
| Security plans | `security/` |
| Observability configs | `observability/` |
| Portfolio material | `portfolio/` |

## Core Design Principles

- Every legal, HR, compliance, or policy answer must be source-grounded.
- No direct model calls outside the model gateway.
- No secrets in source code.
- Every model call should include prompt version, model version, evaluation context, and audit metadata.
- Retrieval must be evaluated separately from generation.
- Guardrails are not optional; they are part of the application architecture.
- Saudi compliance alignment must be described as alignment, not certification.
- Observability must include logs, metrics, traces, audit events, cost, and model quality indicators.

## Typical Request Flow

1. User request enters API Gateway.
2. Auth, RBAC, WAF, rate limit, and policy checks run.
3. Orchestrator classifies request and builds context.
4. RAG pipeline rewrites query, retrieves, reranks, and builds citations.
5. Model router selects local or external provider through LLM Gateway.
6. Guardrails run before and after model generation.
7. Human-in-the-loop approval is required for high-risk actions.
8. Response returns with citations, disclaimers, and audit metadata.
9. Logs, metrics, traces, costs, and quality scores are captured.

## Remaining Upgrade Paths

1. Add managed-cloud deployment evidence if this is later deployed to EKS, AKS, or GKE.
2. Add a demo video link and curated screenshots for the portfolio page.
3. Add real Trivy/Syft/Cosign runs when those tools are available in CI or release automation.
4. Add organization-managed IdP evidence before claiming production SSO.

## Disclaimer

This repository is for portfolio and reference architecture purposes. It does not provide legal advice and does not claim compliance certification. Replace placeholders with actual implemented evidence before making production claims.
