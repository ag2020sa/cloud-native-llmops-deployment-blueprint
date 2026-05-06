# Keycloak OIDC Demo Evidence

This document describes a local Keycloak demo path for exercising the API's OIDC/RBAC mode. It is not a production SSO tenant, not a managed IdP deployment, and not a compliance certification.

## What Exists

- Keycloak realm export: `configs/keycloak/llmops-demo-realm.json`
- Local compose file: `docker-compose.keycloak.yml`
- Evidence validator: `scripts/validate_oidc_demo_config.py`
- Auth validator tests: `tests/test_oidc_auth.py`

The demo realm defines:

- realm: `llmops-demo`
- client: `llmops-api`
- roles: `admin`, `viewer`, `rag_user`, `evaluator`, `security_admin`
- demo users: `demo-admin`, `demo-viewer`

The passwords in the realm export are demo-only bootstrap values and are marked temporary. Do not use them outside local demo runs.

## Run Local Keycloak

```bash
docker compose -f docker-compose.keycloak.yml up -d
```

Expected issuer:

```text
http://localhost:18082/realms/llmops-demo
```

Expected JWKS URL:

```text
http://localhost:18082/realms/llmops-demo/protocol/openid-connect/certs
```

Configure API OIDC mode:

```bash
export LLMOPS_AUTH_MODE=oidc
export LLMOPS_OIDC_ISSUER=http://localhost:18082/realms/llmops-demo
export LLMOPS_OIDC_AUDIENCE=llmops-api
export LLMOPS_OIDC_JWKS_URL=http://localhost:18082/realms/llmops-demo/protocol/openid-connect/certs
export LLMOPS_OIDC_ALLOWED_ALGORITHMS=RS256
export LLMOPS_OIDC_ROLE_CLAIM=roles
export LLMOPS_OIDC_TENANT_CLAIM=tid
export LLMOPS_OIDC_SUBJECT_CLAIM=sub
export LLMOPS_OIDC_ADMIN_ROLE=admin
```

## Evidence Generation

```bash
make oidc-demo-evidence
```

The generated evidence checks the realm export, local compose file, expected issuer/JWKS values, client ID, configured roles, and claim boundary. Reports are written under `security/reports/oidc/`.

## Boundaries

- The API already validates issuer, audience, expiry, algorithm, JWKS, and admin role enforcement.
- This Keycloak setup is local IdP configuration evidence only.
- The current UI supports Bearer token entry and role display; it is not a full browser redirect/login flow.
- Production still requires organization-managed IdP configuration, TLS, key rotation, role/group governance, tenant policy, and auth decision audit events.
