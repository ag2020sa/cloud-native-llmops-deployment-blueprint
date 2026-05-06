from dataclasses import dataclass
from hmac import compare_digest

import jwt
from fastapi import Header, HTTPException, Request, status
from jwt import PyJWKClient
from jwt.exceptions import InvalidTokenError

from ..settings import get_settings
from .audit import append_auth_decision_event


@dataclass
class Principal:
    user_id: str
    tenant_id: str
    roles: list[str]
    token_jti: str | None = None


def require_role(principal: Principal, role: str) -> bool:
    return role in principal.roles


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token is required.",
        )
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header must use Bearer scheme.",
        )
    return token


def _normalise_roles(raw_roles: object) -> list[str]:
    if isinstance(raw_roles, str):
        return _split_csv(raw_roles) or [raw_roles]
    if isinstance(raw_roles, list):
        return [str(role) for role in raw_roles]
    return []


def _decode_oidc_token(token: str) -> dict:
    settings = get_settings()
    algorithms = _split_csv(settings.oidc_allowed_algorithms)
    if not algorithms:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="OIDC allowed algorithms are not configured.",
        )

    try:
        if any(algorithm.startswith("HS") for algorithm in algorithms):
            if not settings.oidc_demo_hs256_secret:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="HS256 OIDC mode requires an explicit demo secret.",
                )
            return jwt.decode(
                token,
                settings.oidc_demo_hs256_secret,
                algorithms=algorithms,
                audience=settings.oidc_audience,
                issuer=settings.oidc_issuer,
            )

        if not settings.oidc_jwks_url:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="OIDC JWKS URL is required for asymmetric token validation.",
            )
        signing_key = PyJWKClient(settings.oidc_jwks_url).get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            signing_key.key,
            algorithms=algorithms,
            audience=settings.oidc_audience,
            issuer=settings.oidc_issuer,
        )
    except HTTPException:
        raise
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid OIDC token: {exc.__class__.__name__}",
        ) from exc


def require_oidc_principal(authorization: str | None = Header(default=None)) -> Principal:
    settings = get_settings()
    if not settings.oidc_issuer or not settings.oidc_audience:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="OIDC issuer and audience must be configured.",
        )
    claims = _decode_oidc_token(_extract_bearer_token(authorization))
    user_id = str(claims.get(settings.oidc_subject_claim) or claims.get("sub") or "unknown")
    tenant_id = str(claims.get(settings.oidc_tenant_claim) or "default")
    roles = _normalise_roles(claims.get(settings.oidc_role_claim))
    token_jti = claims.get("jti")
    return Principal(
        user_id=user_id,
        tenant_id=tenant_id,
        roles=roles,
        token_jti=str(token_jti) if token_jti else None,
    )


def _route_from_request(request: Request | None) -> tuple[str, str]:
    if not request:
        return "unknown", "unknown"
    return request.url.path, request.method


def _record_auth_decision(
    *,
    request: Request | None,
    decision: str,
    reason_code: str,
    required_role: str | None = None,
    principal: Principal | None = None,
) -> None:
    settings = get_settings()
    route, method = _route_from_request(request)
    append_auth_decision_event(
        decision=decision,
        reason_code=reason_code,
        route=route,
        method=method,
        auth_mode=settings.auth_mode,
        required_role=required_role,
        granted_roles=principal.roles if principal else [],
        user_id=principal.user_id if principal else None,
        tenant_id=principal.tenant_id if principal else None,
        issuer=settings.oidc_issuer if settings.auth_mode == "oidc" else None,
        token_jti=principal.token_jti if principal else None,
    )


def _resolve_current_principal(
    *,
    request: Request | None,
    authorization: str | None,
    x_admin_api_key: str | None,
    record_decision: bool,
) -> Principal:
    settings = get_settings()
    if not settings.rbac_enabled:
        principal = Principal(user_id="demo-admin", tenant_id="demo", roles=["admin"])
        if record_decision:
            _record_auth_decision(
                request=request,
                decision="allow",
                reason_code="rbac_disabled",
                principal=principal,
            )
        return principal

    if settings.auth_mode == "oidc":
        try:
            principal = require_oidc_principal(authorization)
        except HTTPException:
            if record_decision:
                _record_auth_decision(
                    request=request,
                    decision="deny",
                    reason_code="oidc_principal_invalid",
                )
            raise
        if record_decision:
            _record_auth_decision(
                request=request,
                decision="allow",
                reason_code="oidc_principal_valid",
                principal=principal,
            )
        return principal

    if not x_admin_api_key:
        principal = Principal(user_id="demo-viewer", tenant_id="demo", roles=["viewer"])
        if record_decision:
            _record_auth_decision(
                request=request,
                decision="allow",
                reason_code="demo_viewer_default",
                principal=principal,
            )
        return principal

    if not compare_digest(x_admin_api_key, settings.admin_api_key):
        if record_decision:
            _record_auth_decision(
                request=request,
                decision="deny",
                reason_code="demo_admin_api_key_invalid",
                required_role=settings.oidc_admin_role,
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin credentials are required for this operation.",
        )

    principal = Principal(user_id="demo-admin", tenant_id="demo", roles=["admin"])
    if record_decision:
        _record_auth_decision(
            request=request,
            decision="allow",
            reason_code="demo_admin_api_key_valid",
            required_role=settings.oidc_admin_role,
            principal=principal,
        )
    return principal


def require_current_principal(
    request: Request,
    authorization: str | None = Header(default=None),
    x_admin_api_key: str | None = Header(default=None),
) -> Principal:
    return _resolve_current_principal(
        request=request,
        authorization=authorization,
        x_admin_api_key=x_admin_api_key,
        record_decision=True,
    )


def require_admin_principal(
    request: Request,
    authorization: str | None = Header(default=None),
    x_admin_api_key: str | None = Header(default=None),
) -> Principal:
    settings = get_settings()
    principal = _resolve_current_principal(
        request=request,
        authorization=authorization,
        x_admin_api_key=x_admin_api_key,
        record_decision=False,
    )
    if not require_role(principal, settings.oidc_admin_role):
        _record_auth_decision(
            request=request,
            decision="deny",
            reason_code="required_role_missing",
            required_role=settings.oidc_admin_role,
            principal=principal,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role is required for this operation.",
        )
    _record_auth_decision(
        request=request,
        decision="allow",
        reason_code="required_role_present",
        required_role=settings.oidc_admin_role,
        principal=principal,
    )
    return principal


require_admin_api_key = require_admin_principal
