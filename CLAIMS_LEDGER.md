# Claims Ledger

This ledger keeps portfolio and CV language tied to repository evidence. Use
`Blueprint`, `Reference Architecture`, `Implementation Scaffold`, or
`validated local demo` unless production evidence exists.

## Claim Classifications

| Claim | Classification | Evidence | Safe wording |
|---|---|---|---|
| Cloud-native LLMOps architecture blueprint | Documented Blueprint | `architecture/cloud_native_llmops_deployment_blueprint_v2_4k.png`, `architecture/canonical_design.md`, `architecture/layer_reference.md` | Designed a cloud-native LLMOps deployment blueprint. |
| FastAPI API scaffold for Arabic RAG workflows | Implemented | `src/llmops_rag/main.py`, `src/llmops_rag/api/`, `tests/test_health.py` | Implemented a FastAPI scaffold with health, readiness, RAG, eval, audit, auth, and admin routes. |
| Admin/RAG UI | Implemented | `web/admin-ui/`, `tests/test_health.py`, `portfolio/evidence_pack/admin_ui_k8s.png` | Built a FastAPI-served portfolio admin/RAG UI. |
| RAG response contract with Arabic answer, citations, trace, safety, model, audit ID, and disclaimer | Implemented | `src/llmops_rag/schemas.py`, `src/llmops_rag/api/chat.py`, `tests/test_health.py` | Implemented a source-grounded Arabic RAG response contract. |
| Source intake with metadata, checksum, Markdown/Text parsing, and optional PDF/DOCX adapters | Implemented | `src/llmops_rag/rag/intake.py`, `src/llmops_rag/rag/parsers.py`, `tests/test_source_intake.py`, `tests/test_document_upload_intake.py` | Implemented source-intake controls for demo documents and optional parser adapters. |
| Qdrant indexing/search path | Implemented | `src/llmops_rag/rag/qdrant_store.py`, `src/llmops_rag/rag/indexer.py`, `tests/test_rag_indexing.py` | Implemented a baseline Qdrant indexing/search path with deterministic local fallback. |
| LLM/model gateway | Scaffolded | `src/llmops_rag/llm_gateway/`, `architecture/adrs/ADR-0002-model-gateway.md`, `tests/test_gateway.py` | Added a model-gateway scaffold and routing tests. |
| External model providers such as OpenAI/Azure/Bedrock/Vertex | Not Yet Implemented | `configs/model_registry.yaml`, `docs/local_model_adapters.md` | External providers are documented/configured as optional future adapters, not integrated. |
| RAG quality controls and evaluation gates | Implemented | `src/llmops_rag/rag/quality.py`, `src/llmops_rag/evals/`, `data/golden_sets/rag_goldens.yaml`, `tests/test_evals.py` | Implemented baseline RAG quality controls and 6-case Arabic demo evaluation gates. |
| Prompt-injection and PII guardrail baselines | Implemented | `src/llmops_rag/security/prompt_injection.py`, `src/llmops_rag/security/pii.py`, `tests/test_prompt_injection.py`, `tests/test_pii.py` | Implemented rule-based guardrail baselines for portfolio validation. |
| Human-in-the-loop review queue | Implemented | `src/llmops_rag/security/human_review.py`, `src/llmops_rag/api/human_review.py`, `tests/test_human_review_queue.py` | Implemented a baseline admin-gated human review queue for escalations. |
| Tamper-evident audit JSONL | Implemented | `src/llmops_rag/security/audit.py`, `src/llmops_rag/api/audit.py`, `tests/test_audit_hash_chain.py`, `scripts/verify_audit_log.py` | Implemented local tamper-evident audit logging for demo mode. |
| Production immutable audit store | Not Yet Implemented | `security/production_audit_store_retention.md` | Production immutable audit storage is documented as a deployment requirement. |
| OIDC/RBAC production path | Implemented | `src/llmops_rag/security/auth.py`, `src/llmops_rag/api/auth.py`, `tests/test_oidc_auth.py`, `security/keycloak_oidc_demo.md` | Implemented OIDC/JWT validation and role checks; production IdP evidence is still required. |
| Kubernetes manifests | Scaffolded | `k8s/`, `scripts/validate_deployment_manifests.py`, `tests/test_manifests.py` | Added Kubernetes manifests with local render/runtime validation evidence. |
| Local kind Kubernetes runtime proof | Implemented | `scripts/k8s_runtime_proof.py`, `deployment/reports/k8s_runtime_proof.md`, `tests/test_k8s_runtime_proof.py` | Captured local kind runtime proof; this is not managed-cloud deployment evidence. |
| Helm chart | Scaffolded | `helm/llmops-rag/`, `scripts/validate_deployment_manifests.py` | Added a starter Helm chart and render validation. |
| GitOps examples | Scaffolded | `gitops/argocd/application-dev.yaml`, `gitops/argocd/application-prod.yaml`, `gitops/README.md` | Added Argo CD example applications. |
| CI/CD workflow | Implemented | `.github/workflows/ci.yml` | CI installs the package, runs lint, pytest, Bandit, claims validation, manifest validation, and eval gates. |
| Observability config and API metrics | Implemented | `src/llmops_rag/telemetry/`, `observability/`, `tests/test_health.py` | Added structured logs, request/correlation IDs, Prometheus-style metrics, and OTel collector config. |
| Saudi PDPL/NCA alignment | Documented Blueprint | `security/pdpl_nca_alignment.md` | Documented Saudi compliance alignment considerations; no certification is claimed. |
| OWASP LLM security testing plan | Documented Blueprint | `security/owasp_llm_top10_test_plan.md`, `security/ai_security_test_cases.yaml` | Documented OWASP LLM risk tests and sample cases. |
| Supply-chain evidence | Implemented | `scripts/generate_supply_chain_evidence.py`, `security/supply_chain_security.md`, `tests/test_supply_chain.py` | Generates local supply-chain evidence with optional tool results. |
| Production deployment at scale | Not Yet Implemented | None | Do not claim production deployment or scale. |
| Formal NCA/PDPL compliance certification | Not Yet Implemented | None | Do not claim certification or legal validation. |

## Safe CV / Portfolio Claims

- Designed a cloud-native LLMOps deployment blueprint for secure Arabic RAG systems covering Kubernetes, GitOps, observability, AI security testing, and Saudi compliance alignment.
- Implemented a portfolio FastAPI scaffold with Arabic RAG response contracts, citations, audit metadata, evaluation gates, and baseline guardrails.
- Built Kubernetes, Helm, Argo CD, Docker Compose, and CI validation artifacts for a secure Arabic RAG/LLMOps reference architecture.
- Added source-intake metadata, checksum validation, source freshness controls, and human-review escalation for regulated HR/legal/compliance scenarios.

## Do Not Claim Yet

- Production deployment at scale.
- Managed cloud deployment on EKS, AKS, or GKE.
- Formal NCA ECC, PDPL, ISO, SOC, or government compliance certification.
- Full external model-provider integration across all providers.
- Completed enterprise AI red-team validation.
