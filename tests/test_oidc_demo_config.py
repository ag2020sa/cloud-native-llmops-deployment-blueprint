import importlib.util
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "validate_oidc_demo_config.py"
SPEC = importlib.util.spec_from_file_location("validate_oidc_demo_config", SCRIPT_PATH)
assert SPEC and SPEC.loader
validate_oidc_demo_config = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validate_oidc_demo_config)


def test_keycloak_demo_realm_has_required_client_roles_and_boundary(tmp_path):
    result = validate_oidc_demo_config.build_oidc_demo_evidence(report_dir=tmp_path)

    assert result["status"] == "ok"
    assert "not a production SSO" in result["claim_boundary"]
    assert result["realm"] == "llmops-demo"
    assert result["audience"] == "llmops-api"
    assert result["issuer"] == "http://localhost:18082/realms/llmops-demo"
    assert "llmops-api" in result["clients"]
    assert {"admin", "viewer", "rag_user", "evaluator", "security_admin"}.issubset(result["roles"])
    assert ":latest" not in result["compose_image"]
    assert Path(result["reports"]["json"]).exists()
