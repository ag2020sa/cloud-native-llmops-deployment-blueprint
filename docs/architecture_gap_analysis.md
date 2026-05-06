# Architecture Gap Analysis

## Purpose

This gap analysis maps the canonical final visual design to the current repository evidence. It should be used to decide what to implement next without overclaiming the project status.

Canonical visual:

```text
architecture/cloud_native_llmops_deployment_blueprint_v2_4k.png
```

## Current Completion Estimate

| Scope | Estimated Completion | Basis |
|---|---:|---|
| Architecture and portfolio blueprint | 96% | Canonical visual, architecture docs, ADRs, case study material, security docs, implemented baseline OIDC/RBAC path with local Keycloak demo evidence, sanitized auth-decision audit events, local tamper-evident audit baseline, source freshness controls, production audit-store path, supply-chain evidence notes with local image inspection, evaluation evidence summary, local embedding benchmark notes, local adapter docs, portfolio docs, role-gated UI baseline, K8s runtime proof report, portfolio evidence pack, and current execution/status docs exist. |
| Working implementation scaffold | 98% | FastAPI scaffold, `/v1` contract aliases including `question_ar`, FastAPI-served role-gated Admin/RAG UI, health/readiness/version endpoints, CI, baseline RAG response contract, hash-chain audit JSONL persistence and verification, sanitized auth-decision auditing, source freshness scoring in RAG responses/audit metadata, audit retention config checks, demo admin API-key protection, baseline OIDC/JWT validation and admin role checks, local Keycloak realm/compose evidence, mock gateway, deterministic/semantic-hash/optional sentence-transformers embedding adapters, local embedding benchmark harness, optional Qdrant index/search path, 6-case Arabic demo golden evaluation, report export, deployment manifest validation, local kind runtime proof, portfolio evidence pack, Docker Compose smoke proof, observability wiring, supply-chain evidence generation with local Docker image inspection, digest-locked Qdrant image, security baselines, and platform scaffolds exist. |
| Full project target from the visual | 93% | Reproducibility, CI, minimal Qdrant RAG, role-gated UI baseline, response contract, tamper-evident audit persistence, sanitized auth-decision audit events, source freshness controls, audit retention/readiness checks, demo admin protection, baseline OIDC/JWT validation, local Keycloak OIDC demo evidence, expanded demo eval gates, embedding benchmark reports, optional local sentence-transformers adapter path, supply-chain evidence with local image inspection and Compose image pinning, K8s/Helm validation, local kind runtime proof, portfolio evidence pack with UI screenshot, local Compose runtime proof, and baseline observability improved, but full model providers, organization-managed IdP evidence, production-sized eval datasets, installed sentence-transformers artifact evidence, production immutable audit store, installed Syft/Trivy/Cosign execution artifacts, production telemetry exporters, and managed cloud deployment evidence remain open. |

## Executive Summary

The repository is strongest as a portfolio-grade secure LLMOps blueprint. It already has a coherent seven-layer architecture, starter FastAPI service, mock model gateway, deterministic demo RAG flow, baseline security controls, Kubernetes/Helm/GitOps scaffolds, observability config, and Saudi compliance alignment notes.

The largest gap is converting scaffolded components into working evidence:

- real dependency-ready local setup;
- production-grade semantic embeddings and hybrid retrieval;
- provider adapter implementation through the LLM gateway;
- larger, source-backed evaluation datasets and reports;
- deployment evidence, production telemetry exporter evidence, and screenshots.

## Verification Notes

Commands run after creating a local `.venv` and installing `requirements-dev.txt`:

```bash
.venv/bin/ruff check src tests scripts
.venv/bin/pytest -q
.venv/bin/bandit -r src scripts
PYTHONPATH=src .venv/bin/python scripts/run_evals.py --fail-on-gate-failure --write-report
PYTHONPATH=src .venv/bin/python scripts/validate_deployment_manifests.py
SMOKE_BUILD=false bash scripts/docker_compose_smoke.sh
```

Result:

```text
Ruff passed.
Pytest passed: see `IMPLEMENTATION_STATUS.md` for the latest count.
Bandit passed with no issues identified.
Evaluation runner passed the baseline demo gates.
Deployment manifest validation passed local YAML validation plus Helm/Kustomize render validation.
Docker Compose smoke passed locally against API, Qdrant, Redis, PostgreSQL, admin indexing, RAG query, and evaluation endpoint.
Kubernetes runtime proof passed against a local kind cluster with API, Redis, PostgreSQL, Qdrant, services, endpoints, and `/ready` captured.
Portfolio evidence pack passed against the local Kubernetes port-forward with `/health`, `/ready`, `/v1/auth/session`, `/v1/audit/events/verify`, `/ui/`, `question_ar` RAG query, and a UI screenshot captured.
```

Interpretation:

- The local reproducibility baseline is now working through `.venv`.
- Evaluation can be claimed as a baseline demo gate, not as broad production validation.

## Layer-by-Layer Gap Map

| Visual Area | Current Status | Evidence | Main Gap | Priority |
|---|---|---|---|---|
| Canonical architecture visual | blueprint | `architecture/cloud_native_llmops_deployment_blueprint_v2_4k.png`, `architecture/canonical_design.md` | Keep secondary docs synchronized. | P0 |
| Client and access layer | implemented baseline | `web/admin-ui/`, `README.md`, `architecture/layer_reference.md`, `security/production_auth_oidc_rbac.md`, `security/keycloak_oidc_demo.md`, `configs/keycloak/llmops-demo-realm.json`, `docker-compose.keycloak.yml`, `k8s/base/ingress.yaml`, `src/llmops_rag/security/auth.py`, `src/llmops_rag/api/auth.py` | FastAPI-served Admin/RAG UI, Bearer token session display, role-gated admin controls, demo admin API-key protection, baseline OIDC/RBAC validation, and local Keycloak demo configuration evidence exist. Remaining gap: hosted IdP login redirect flow, richer admin workflows, WAF integration, and organization-managed IdP evidence. | P1 |
| FastAPI backend | scaffolded/implemented | `src/llmops_rag/main.py`, `src/llmops_rag/api/`, `web/admin-ui/`, `tests/test_health.py`, `tests/test_oidc_auth.py`, `tests/test_oidc_demo_config.py` | Canonical `/v1` aliases, `/ready`, `/version`, `/ui/`, `/v1/auth/session`, RAG response contract, demo admin route protection, baseline OIDC admin role protection, and local Keycloak demo evidence exist. Remaining gap: fully typed service layer and organization-managed IdP integration evidence. | P1 |
| Agent/workflow orchestrator | planned/documented | `architecture/request_flow.md`, `architecture/canonical_design.md` | No explicit workflow state machine or orchestrator module. | P1 |
| Prompt management | scaffolded by metadata | `src/llmops_rag/settings.py` | Prompt versions exist as config only; no prompt registry/templates/tests. | P1 |
| Session and conversation manager | planned | Architecture docs | No session store, conversation state, tenant policy loading, or Redis-backed state. | P2 |
| Feature flags/config service | scaffolded | `configs/`, `src/llmops_rag/settings.py` | Static config only; no runtime flags or tenant config model. | P2 |
| Model router | scaffolded | `src/llmops_rag/llm_gateway/router.py` | Routing is minimal; no task/risk/cost/provider availability inputs. | P1 |
| LLM/model gateway | scaffolded | `src/llmops_rag/llm_gateway/` | Mock provider only; no Ollama/vLLM/OpenAI/Azure/Bedrock/Vertex adapters. | P1 |
| Guardrails/policy engine | scaffolded | `src/llmops_rag/security/`, `security/ai_security_test_cases.yaml` | Rule baselines only; no full policy decision object or output schema enforcement. | P1 |
| Human-in-the-loop approval | implemented baseline | `src/llmops_rag/security/policy.py`, `src/llmops_rag/security/human_review.py`, `src/llmops_rag/api/human_review.py`, `src/llmops_rag/api/health.py`, `web/admin-ui/`, `tests/test_human_review_queue.py` | Escalated requests create pending review items, admin users can list/get/update them, and create/update actions are audit logged. Storage uses PostgreSQL when available in `auto` mode, with JSON fallback for lightweight local demos. Remaining gap: assignment, notifications, approval SLAs, and managed production workflow persistence evidence. | P2 |
| Document parser/chunker | implemented baseline | `src/llmops_rag/rag/parsers.py`, `src/llmops_rag/rag/intake.py`, `src/llmops_rag/rag/chunking.py`, `src/llmops_rag/rag/indexer.py`, `src/llmops_rag/api/ingest.py`, `data/source_manifests/demo_sources.yaml`, `scripts/validate_source_intake.py`, `tests/test_source_intake.py`, `tests/test_document_upload_intake.py` | Source manifests validate required metadata and checksums, Markdown/Text admin uploads are parsed and indexed, optional PDF/DOCX adapters are available through optional dependencies, and chunk metadata carries checksum/classification/retention/version/freshness fields. Remaining gap: official-source ingestion evidence and richer HTML/table extraction. | P1 |
| Indexing pipeline | implemented baseline | `src/llmops_rag/rag/indexer.py`, `src/llmops_rag/rag/qdrant_store.py`, `src/llmops_rag/rag/intake.py`, `src/llmops_rag/rag/parsers.py` | Minimal parse/validate/chunk/embed/upsert path exists with validated intake metadata and source checksums. Remaining gap: retries and persistent indexing job records. | P1 |
| Embedding service | implemented baseline | `src/llmops_rag/rag/embeddings.py`, `src/llmops_rag/evals/embedding_benchmark.py`, `scripts/run_embedding_benchmark.py`, `requirements-optional.txt`, `configs/model_registry.yaml`, `docs/local_model_adapters.md`, `tests/test_rag_indexing.py` | Deterministic hash, lightweight semantic-hash, optional sentence-transformers adapters, and local embedding benchmark reports exist. Remaining gap: installed model artifact evidence, benchmark with the real optional adapter, and versioned model checksum. | P1 |
| Query rewriter | scaffolded | `src/llmops_rag/rag/query_rewriter.py` | Deterministic baseline only; no Arabic normalization/evaluation evidence. | P2 |
| Hybrid search/retriever | implemented baseline | `src/llmops_rag/rag/retrieval.py`, `src/llmops_rag/rag/qdrant_store.py` | Tries Qdrant vector search first and falls back to demo chunks outside prod. Remaining gap: hybrid keyword+vector search, metadata filters, and reranking. | P1 |
| Reranker | planned | Architecture docs | No reranker implementation. | P2 |
| Citation builder | implemented baseline | `src/llmops_rag/rag/citations.py`, `src/llmops_rag/schemas.py` | Expanded citation fields exist. Remaining gap: stronger citation precision validation against golden sets. | P1 |
| Source freshness | implemented baseline | `src/llmops_rag/rag/freshness.py`, `src/llmops_rag/rag/quality.py`, `src/llmops_rag/api/chat.py`, `src/llmops_rag/security/policy.py`, `tests/test_source_freshness.py`, `tests/test_source_freshness_policy.py` | Computes freshness from explicit status or source dates, includes status in RAG response, quality, and audit metadata, and escalates regulated HR/legal/compliance queries when sources are stale, unknown, or mixed. Remaining gap: larger real-source policy tuning against approved documents. | P1 |
| Data stores | validated baseline | `docker-compose.yml`, `scripts/docker_compose_smoke.sh`, `k8s/base/postgres-statefulset.yaml`, `k8s/base/qdrant-statefulset.yaml`, `k8s/base/redis-deployment.yaml` | Compose smoke proves API startup with Qdrant, Redis, and PostgreSQL readiness; Qdrant is used for optional indexing/search. Remaining gap: real PostgreSQL/Redis application persistence beyond readiness checks. | P1 |
| RAG quality controls | scaffolded | `src/llmops_rag/rag/quality.py`, `tests/test_rag_quality.py` | Demo metrics only; no real recall/citation precision/hallucination checks. | P1 |
| Local model serving | planned/scaffolded | `configs/model_gateway.yaml`, architecture docs | No Ollama/vLLM/TGI adapter or compose service. | P1 |
| External model APIs | planned | Settings disable external providers by default | No optional provider adapters or egress policy implementation. | P2 |
| Model registry | planned | Architecture docs | No registry data model or model version manifest. | P2 |
| Evaluation sandbox | implemented baseline | `evaluation/`, `src/llmops_rag/evals/`, `data/golden_sets/rag_goldens.yaml`, `data/evaluation_sources/arabic_demo_policy_sources.yaml`, `docs/evaluation_evidence.md`, `tests/test_evals.py` | Golden runner loads 6 Arabic synthetic demo cases, returns pass/fail gates, exports JSON/Markdown reports, and has curated evidence notes. Remaining gap: larger source-backed dataset from real approved documents and release evidence. | P1 |
| Canary/shadow deployment | documented/scaffolded | Helm/GitOps docs | No real canary strategy or traffic split manifests. | P3 |
| Prompt/output cache | planned | Architecture docs | No cache integration. | P3 |
| Kubernetes runtime | validated baseline | `k8s/base/`, `k8s/overlays/`, `scripts/validate_deployment_manifests.py`, `scripts/k8s_runtime_proof.py`, `deployment/reports/k8s_runtime_proof.json`, `deployment/reports/k8s_runtime_proof.md` | Local kind runtime proof captured Ready node, namespace, API replicas, Redis, PostgreSQL, Qdrant, services, endpoints, and `/ready` dependency status. Remaining gap: managed cloud cluster deployment, ingress controller evidence, TLS, and metrics-server/HPA evidence. | P1 |
| Portfolio evidence pack | validated baseline | `portfolio/evidence_pack/`, `scripts/generate_portfolio_evidence_pack.py`, `tests/test_portfolio_evidence_pack.py` | Captures claim boundary, local kind runtime status, health/ready/UI/RAG checks, and UI screenshot. Remaining gap: curated demo video and managed-cloud screenshots if later deployed. | P1 |
| Helm chart | scaffolded/validated baseline | `helm/llmops-rag/`, `.github/workflows/ci.yml` | CI installs Helm and runs lint/template through the manifest validation script. Remaining gap: installed release evidence. | P2 |
| GitOps | scaffolded | `gitops/argocd/` | Example apps only; no Argo sync evidence. | P3 |
| Terraform/cloud boundary | scaffolded | `infra/terraform/` | Generic placeholder; no provider-specific VPC/subnet/KMS/private endpoint modules. | P2 |
| CI/CD pipeline | implemented baseline | `.github/workflows/ci.yml` | CI installs dependencies, runs Ruff, pytest, Bandit, K8s/Helm render validation, and failing evaluation gates. Remaining gap: SBOM, image signing, and deployment promotion workflow. | P1 |
| SBOM/image signing | implemented baseline | `scripts/generate_supply_chain_evidence.py`, `security/supply_chain_security.md`, `.github/workflows/ci.yml`, `tests/test_supply_chain.py`, `docker-compose.yml`, `k8s/base/` | Generates SBOM-style inventory, hashes build/CI artifacts, records Compose images, inspects the local Docker image, conditionally executes Syft/Trivy/Cosign when installed, and prevents `latest` image tags in Compose/K8s/Helm tests. Remaining gap: installed scanner/signature artifacts, registry push, and admission verification. | P1 |
| Evaluation gates | implemented baseline | `configs/evaluation.yaml`, `src/llmops_rag/evals/`, `.github/workflows/ci.yml`, `docs/evaluation_evidence.md` | Gates compute citation, retrieval, and safety scores over 6 demo goldens; CI can fail on gate failure; reports export to JSON/Markdown. Remaining gap: production-scale datasets and release evidence. | P1 |
| Observability | implemented baseline | `observability/`, `src/llmops_rag/telemetry/`, `src/llmops_rag/main.py`, `tests/test_health.py` | API emits correlation IDs, structured request logs, `/metrics`, HTTP/RAG/LLM metrics, and lightweight RAG/model span timings. Remaining gap: OpenTelemetry SDK exporters, dashboards, alerts, and production trace backend evidence. | P1 |
| Audit logs | implemented/documented baseline | `src/llmops_rag/security/audit.py`, `src/llmops_rag/security/auth.py`, `src/llmops_rag/api/audit.py`, `scripts/verify_audit_log.py`, `security/production_audit_store_retention.md`, `tests/test_audit_hash_chain.py`, `tests/test_oidc_auth.py`, `tests/test_security_docs.py` | Local tamper-evident hash-chain JSONL append/retrieve/verify exists for AI workflow and sanitized auth-decision events plus retention config validation and production audit-store requirements. Remaining gap: production immutable backend, tenant-scoped audit reads, and retention enforcement evidence. | P1 |
| Security controls | documented/scaffolded | `security/`, `src/llmops_rag/security/`, `k8s/base/networkpolicy.yaml` | Baseline only; no full enforcement chain or automated security suite run. | P1 |
| Saudi compliance alignment | documented | `security/pdpl_nca_alignment.md` | Alignment notes only; no compliance evidence pack or certification claim. | P2 |
| Local developer setup | validated baseline | `.env.example`, `requirements.txt`, `requirements-dev.txt`, `.gitignore`, `scripts/docker_compose_smoke.sh` | `.venv` install, checks, and Docker Compose smoke work locally. Remaining gap: one-command bootstrap polish and captured portfolio run artifacts. | P1 |

## P0 Implementation Backlog

These are the smartest next fixes because they turn the blueprint into something reviewers can run and trust:

1. Install Syft/Trivy/Cosign in a dedicated toolchain environment and capture completed scan/SBOM/signature-discovery artifacts.
2. Install optional sentence-transformers in a dedicated environment and capture model artifact/checksum evidence if dependency footprint is acceptable.
3. Capture a short demo video from the evidence pack and UI.
4. Add organization-managed IdP setup notes for Entra ID/Okta if needed.
5. Implement a production immutable audit backend when production deployment becomes the priority.

## Recommended Delivery Order

| Step | Outcome | Why It Comes First |
|---|---|---|
| 1 | Installed Syft/Trivy/Cosign execution evidence | Moves supply-chain controls from local inspection to scanner/SBOM/signature artifacts. |
| 2 | Installed optional embedding model artifact evidence | Shows quality impact when the real adapter is installed and pinned. |
| 3 | Production immutable audit backend | Moves from local tamper evidence to production-grade retention and legal-hold evidence. |

## Updated Claim Boundary

Safe current claim:

```text
Designed and scaffolded a cloud-native LLMOps blueprint for secure Arabic RAG systems, including FastAPI service structure, Admin/RAG UI baseline, model gateway pattern, demo retrieval/citation flow, optional local embedding adapter path, security guardrail baselines, tamper-evident local audit logging, 6-case Arabic demo evaluation gates, Docker Compose smoke proof, local kind Kubernetes runtime proof, portfolio evidence pack with UI screenshot, Kubernetes/Helm/GitOps scaffolds, baseline API observability, baseline supply-chain evidence generation with image pinning checks, documented production OIDC/RBAC and audit-store upgrade paths, and Saudi compliance alignment notes.
```

Not safe yet:

```text
Fully deployed, production-ready, multi-provider, compliance-certified, or validated at scale.
```
