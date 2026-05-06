import socket
from urllib.parse import urlparse

from fastapi import APIRouter

from .. import __version__
from ..schemas import DependencyStatus, HealthResponse, ReadyResponse, VersionResponse
from ..security.audit import validate_audit_retention_config
from ..security.human_review import get_human_review_store_status
from ..settings import get_settings

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(service=settings.app_name, environment=settings.environment, version=__version__)


def _check_tcp(host: str, port: int, name: str) -> DependencyStatus:
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return DependencyStatus(status="ok")
    except OSError as exc:
        return DependencyStatus(
            status="unavailable",
            detail=f"{name} is not reachable: {exc.__class__.__name__}",
        )


def _check_qdrant(url: str) -> DependencyStatus:
    parsed = urlparse(url)
    host = parsed.hostname
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if not host:
        return DependencyStatus(status="not_configured", detail="qdrant URL has no hostname")
    return _check_tcp(host, port, "qdrant")


@router.get("/ready", response_model=ReadyResponse)
def ready() -> ReadyResponse:
    settings = get_settings()
    audit_config = validate_audit_retention_config()
    human_review_store = get_human_review_store_status()
    dependencies = {
        "qdrant": _check_qdrant(settings.qdrant_url),
        "redis": _check_tcp(settings.redis_host, settings.redis_port, "redis"),
        "postgres": _check_tcp(settings.postgres_host, settings.postgres_port, "postgres"),
        "model_gateway": DependencyStatus(status="ok", detail=f"provider={settings.default_model_provider}"),
        "human_review_store": DependencyStatus(
            status="ok" if human_review_store["status"] == "ok" else "unavailable",
            detail=f"backend={human_review_store['backend']}; {human_review_store['detail']}",
        ),
        "required_config": DependencyStatus(
            status="ok" if audit_config["status"] == "ok" else "misconfigured",
            detail=(
                f"audit_store={audit_config['store_mode']}; "
                f"retention_days={audit_config['retention_days']}; "
                f"tamper_evident={audit_config['tamper_evident']}"
            ),
        ),
    }
    status = "ready" if all(item.status == "ok" for item in dependencies.values()) else "degraded"
    return ReadyResponse(
        status=status,
        service=settings.app_name,
        environment=settings.environment,
        dependencies=dependencies,
    )


@router.get("/version", response_model=VersionResponse)
def version() -> VersionResponse:
    settings = get_settings()
    return VersionResponse(
        app_version=__version__,
        git_commit=settings.git_commit,
        build_timestamp=settings.build_timestamp,
        deployment_release_id=settings.deployment_release_id,
    )
