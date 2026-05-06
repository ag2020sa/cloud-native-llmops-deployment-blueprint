# Production Authentication Upgrade Path

This document defines the production path from the current demo admin API-key guard to enterprise OIDC/SSO and RBAC. The repository now includes a tested baseline OIDC/JWT validator and role-derived admin dependency. This is not a claim that production SSO is implemented with a real enterprise IdP, configured tenant, or validated production deployment.

## Current Demo State

The repository supports two explicit modes:

- `LLMOPS_AUTH_MODE=demo-api-key` for local portfolio mode.
- `LLMOPS_AUTH_MODE=oidc` for JWT/OIDC validation.

In demo mode, unauthenticated UI reads resolve to `demo-viewer`, while admin routes still require `X-Admin-API-Key`.

In OIDC mode, routes derive the `Principal` from a Bearer token after validating issuer, audience, expiry, and algorithm.

Protected-route authorization decisions are written to the tamper-evident audit log with sanitized fields only. The event includes decision, reason code, route, method, required role, granted roles, tenant, issuer, and hashes for user/token identifiers. It does not record raw tokens, API keys, authorization headers, full JWT payloads, or raw `jti`.

Evidence:

- `src/llmops_rag/security/auth.py`
- `src/llmops_rag/api/auth.py`
- `src/llmops_rag/api/ingest.py`
- `configs/keycloak/llmops-demo-realm.json`
- `docker-compose.keycloak.yml`
- `scripts/validate_oidc_demo_config.py`
- `security/keycloak_oidc_demo.md`
- `tests/test_health.py`
- `tests/test_oidc_auth.py`
- `tests/test_oidc_demo_config.py`
- `web/admin-ui/`

Boundaries:

- The API key is demo-only.
- The local HS256 OIDC path is test/demo-only and requires `LLMOPS_OIDC_DEMO_HS256_SECRET`.
- Production-style asymmetric validation requires `LLMOPS_OIDC_JWKS_URL`.
- A local Keycloak demo realm is provided as configuration evidence only.
- No organization-managed production IdP tenant has been configured in this repository.

## Target Production Model

Use OIDC-compatible identity federation through the enterprise identity provider, such as Microsoft Entra ID, Okta, Keycloak, or another approved IdP.

Expected flow:

1. User authenticates through the IdP.
2. Client receives an access token for the API audience.
3. API validates the JWT signature against the IdP JWKS endpoint.
4. API validates issuer, audience, expiry, not-before, token use, and algorithm.
5. API maps token claims to an internal `Principal`.
6. Route dependencies enforce RBAC and tenant policy.
7. Auth decisions are written to structured logs and audit events.

## Required Token Validations

The production validator must reject tokens when:

- issuer does not match `LLMOPS_OIDC_ISSUER`;
- audience does not include `LLMOPS_OIDC_AUDIENCE`;
- token is expired or not yet valid;
- signing algorithm is not in `LLMOPS_OIDC_ALLOWED_ALGORITHMS`;
- JWKS key ID is unknown or cannot be refreshed safely;
- required identity claims are missing;
- tenant claim is missing for tenant-scoped routes;
- role/group claim does not satisfy route requirements.

Do not disable signature validation in any deployed environment.

## Claims Mapping

Map external claims into the internal `Principal` shape:

| Internal Field | Preferred Claim | Fallback Claim | Notes |
|---|---|---|---|
| `user_id` | `sub` | `oid` / `preferred_username` | Store hashed user ID in logs when possible. |
| `tenant_id` | `tid` / `tenant_id` | configured default tenant | Required for multi-tenant production. |
| `roles` | `roles` | `groups` mapped through policy | Group-to-role mapping must be explicit and versioned. |
| `email` | `email` | `preferred_username` | Do not log raw email unless policy allows it. |

## Recommended Role Model

Use least-privilege roles:

| Role | Allowed Surface |
|---|---|
| `viewer` | Health, version, read-only model route metadata where appropriate. |
| `rag_user` | `/v1/chat`, `/v1/rag/query` with tenant policy checks. |
| `evaluator` | `/v1/evals/run`, evaluation report reads. |
| `index_admin` | `/v1/admin/index/build`, `/v1/admin/index/status`. |
| `security_admin` | audit/event investigation and security test reports. |
| `platform_admin` | operational admin APIs; should require stronger controls. |

Administrative routes should require explicit admin roles. High-risk actions should require human approval in addition to RBAC.

## Tenant Policy

Production authorization must evaluate:

- tenant ID;
- user role;
- route/action;
- data classification;
- external model routing permission;
- high-risk domain policy;
- source/document access labels;
- environment, such as staging or prod.

Tenant policy should be loaded from a versioned policy source, not hardcoded in route handlers.

## Audit Requirements

Every authentication or authorization decision for protected routes should emit:

- `request_id`;
- `correlation_id`;
- `audit_event_id` when linked to an AI workflow;
- hashed or pseudonymous `user_id`;
- `tenant_id`;
- route/action;
- required role;
- granted roles;
- decision: `allow` or `deny`;
- reason code;
- identity provider issuer;
- token `jti` hash if available.

Never log raw access tokens, refresh tokens, authorization headers, API keys, or full JWT payloads.

## Migration Plan

| Step | Change | Status Target |
|---|---|---|
| 1 | Keep demo API key for local portfolio mode only. | implemented baseline |
| 2 | Add OIDC settings placeholders and documentation. | implemented baseline |
| 3 | Add JWT validator using JWKS cache and strict issuer/audience checks. | implemented baseline |
| 4 | Replace admin dependency with role-derived principal checks. | implemented baseline |
| 5 | Add role/tenant policy tests for allow and deny paths. | implemented baseline |
| 6 | Add audit events for auth decisions. | implemented baseline |
| 7 | Document IdP setup examples for Entra ID/Okta/Keycloak. | implemented baseline for local Keycloak demo |
| 8 | Disable demo API-key auth outside local/demo environments. | planned |

## Acceptance Criteria Before Production Claim

The project must not claim production authentication until evidence exists for:

- tested JWT validation;
- JWKS rotation handling;
- issuer/audience validation;
- role and tenant authorization tests;
- protected admin routes using OIDC-derived principals;
- denied access audit events;
- no token leakage in logs;
- documentation for IdP configuration;
- explicit local/demo vs production mode separation.
