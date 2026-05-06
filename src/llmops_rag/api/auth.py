from fastapi import APIRouter, Depends

from ..schemas import AuthSessionResponse
from ..security.auth import Principal, require_current_principal
from ..settings import get_settings

router = APIRouter()
CURRENT_PRINCIPAL = Depends(require_current_principal)


@router.get("/session", response_model=AuthSessionResponse)
def session(principal: Principal = CURRENT_PRINCIPAL) -> AuthSessionResponse:
    settings = get_settings()
    return AuthSessionResponse(
        auth_mode=settings.auth_mode,
        user_id=principal.user_id,
        tenant_id=principal.tenant_id,
        roles=principal.roles,
        is_admin=settings.oidc_admin_role in principal.roles,
    )
