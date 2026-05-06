import importlib.util
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "validate_deployment_manifests.py"
SPEC = importlib.util.spec_from_file_location("validate_deployment_manifests", SCRIPT_PATH)
assert SPEC and SPEC.loader
validate_deployment_manifests = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validate_deployment_manifests)


def test_k8s_yaml_validation_finds_required_resources():
    result = validate_deployment_manifests.validate_k8s_yaml()
    assert result["documents"] >= 10
    assert "Deployment" in result["kinds"]
    assert "Service" in result["kinds"]
    assert "NetworkPolicy" in result["kinds"]
