# Layer Reference

## 1. Client & Access Layer

**Purpose:** Secure entry point for all users and clients.

Controls:

- HTTPS/TLS
- API Gateway
- WAF
- Load balancing
- RBAC/SSO target model
- Rate limiting

Current implementation note:

- Local/demo admin routes use a demo API-key dependency.
- Production access should use the OIDC/SSO and RBAC path documented in `security/production_auth_oidc_rbac.md`.

## 2. Application & Orchestration Layer

**Purpose:** Coordinate workflows and enforce policies.

Components:

- FastAPI backend
- Agent/workflow orchestrator
- Prompt management
- Session manager
- Feature flags
- Model router
- LLM gateway
- Guardrails
- Human approval

## 3. Retrieval & Knowledge Layer

**Purpose:** Source-grounded knowledge retrieval.

Controls:

- Document parsing
- Chunking
- Indexing
- Query rewriting
- Hybrid search
- Reranking
- Citation building
- Source freshness checks
- RAG quality scoring

## 4. Model Serving Layer

**Purpose:** Controlled model access.

Capabilities:

- Local model provider
- External provider adapters
- Model registry
- Evaluation sandbox
- Canary/shadow deployment
- Prompt/output cache

## 5. Platform & Runtime Layer

**Purpose:** Cloud-native runtime.

Capabilities:

- Kubernetes
- Namespaces
- CPU/GPU node pools
- HPA/KEDA
- Service mesh
- Secrets/config management
- Persistent storage

## 6. CI/CD & LLMOps Layer

**Purpose:** Safe delivery lifecycle.

Capabilities:

- CI pipeline
- Docker build
- vulnerability scanning
- SBOM
- image signing
- Helm
- GitOps
- Terraform
- prompt/data/model versioning
- evaluation gates
- rollback

## 7. Observability, Reliability & Governance Layer

**Purpose:** Operate and govern system behavior.

Capabilities:

- logs
- metrics
- traces
- OpenTelemetry collector
- model performance dashboard
- drift/quality monitoring
- cost monitoring
- audit logs
- policy/compliance tracking
- SLO/SLA
- disaster recovery
