import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import yaml

DEFAULT_REALM_PATH = Path("configs/keycloak/llmops-demo-realm.json")
DEFAULT_COMPOSE_PATH = Path("docker-compose.keycloak.yml")
DEFAULT_REPORT_DIR = Path("security/reports/oidc")


def _load_realm(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_compose(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _realm_roles(realm: dict) -> list[str]:
    return sorted(role["name"] for role in realm.get("roles", {}).get("realm", []))


def _client_ids(realm: dict) -> list[str]:
    return sorted(client["clientId"] for client in realm.get("clients", []))


def build_oidc_demo_evidence(
    realm_path: Path = DEFAULT_REALM_PATH,
    compose_path: Path = DEFAULT_COMPOSE_PATH,
    report_dir: Path = DEFAULT_REPORT_DIR,
) -> dict:
    report_dir.mkdir(parents=True, exist_ok=True)
    realm = _load_realm(realm_path)
    compose = _load_compose(compose_path)
    realm_name = realm.get("realm")
    issuer = f"http://localhost:18082/realms/{realm_name}"
    jwks_url = f"{issuer}/protocol/openid-connect/certs"
    roles = _realm_roles(realm)
    clients = _client_ids(realm)
    required_roles = {"admin", "viewer", "rag_user", "evaluator", "security_admin"}
    findings = []
    if realm_name != "llmops-demo":
        findings.append("unexpected_realm_name")
    if "llmops-api" not in clients:
        findings.append("missing_llmops_api_client")
    if not required_roles.issubset(set(roles)):
        findings.append("missing_required_roles")
    if "keycloak" not in compose.get("services", {}):
        findings.append("missing_keycloak_compose_service")

    result = {
        "generated_at": datetime.now(UTC).isoformat(),
        "status": "ok" if not findings else "misconfigured",
        "claim_boundary": (
            "Local Keycloak OIDC configuration evidence only. This is not a production SSO "
            "deployment, managed IdP tenant, or compliance certification."
        ),
        "realm_path": str(realm_path),
        "compose_path": str(compose_path),
        "realm": realm_name,
        "issuer": issuer,
        "jwks_url": jwks_url,
        "audience": "llmops-api",
        "roles": roles,
        "clients": clients,
        "demo_users": sorted(user.get("username") for user in realm.get("users", [])),
        "compose_image": compose["services"]["keycloak"]["image"]
        if "keycloak" in compose.get("services", {})
        else None,
        "findings": findings,
    }
    json_path = report_dir / "oidc_demo_evidence.json"
    markdown_path = report_dir / "oidc_demo_evidence.md"
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown_path.write_text(_render_markdown(result), encoding="utf-8")
    result["reports"] = {"json": str(json_path), "markdown": str(markdown_path)}
    return result


def _render_markdown(result: dict) -> str:
    return "\n".join(
        [
            "# OIDC Demo Evidence",
            "",
            result["claim_boundary"],
            "",
            f"- Generated At: `{result['generated_at']}`",
            f"- Status: `{result['status']}`",
            f"- Realm: `{result['realm']}`",
            f"- Audience: `{result['audience']}`",
            f"- Issuer: `{result['issuer']}`",
            f"- JWKS URL: `{result['jwks_url']}`",
            f"- Keycloak Image: `{result['compose_image']}`",
            f"- Roles: `{', '.join(result['roles'])}`",
            f"- Clients: `{', '.join(result['clients'])}`",
            "",
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate local Keycloak/OIDC demo configuration.")
    parser.add_argument("--realm-path", default=str(DEFAULT_REALM_PATH))
    parser.add_argument("--compose-path", default=str(DEFAULT_COMPOSE_PATH))
    parser.add_argument("--report-dir", default=str(DEFAULT_REPORT_DIR))
    args = parser.parse_args()
    result = build_oidc_demo_evidence(
        realm_path=Path(args.realm_path),
        compose_path=Path(args.compose_path),
        report_dir=Path(args.report_dir),
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["status"] != "ok":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
