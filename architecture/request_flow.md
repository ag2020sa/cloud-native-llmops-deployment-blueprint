# Typical Request Flow

1. **User request enters gateway**
   - User calls web/mobile/admin/internal API.
   - Gateway enforces TLS and request validation.

2. **Auth and policy checks**
   - RBAC/SSO validates identity.
   - WAF/rate limits apply.
   - Tenant policy loads.

3. **Orchestrator builds context**
   - Intent is classified.
   - Safety category is assigned.
   - Session state is loaded.
   - Required tools and retrieval strategy are selected.

4. **Retrieve + rerank knowledge**
   - Query rewriter normalizes Arabic query.
   - Hybrid search runs.
   - Retriever returns candidate chunks.
   - Reranker improves relevance.
   - Citation builder prepares evidence.

5. **Route to model**
   - LLM Gateway selects provider.
   - Budget, fallback, and rate policies apply.
   - Prompt version and model version are attached.

6. **Guardrails + optional HITL**
   - Prompt injection and PII checks run.
   - Output is validated.
   - Human approval is required for high-risk actions.

7. **Response returned**
   - Answer includes citations when source-grounding is required.
   - Legal/compliance disclaimer is attached when appropriate.
   - Audit event ID is returned.

8. **Logs / metrics / traces / audit captured**
   - Logs, metrics, traces, cost, model metadata, retrieval metadata, and quality signals are stored.
