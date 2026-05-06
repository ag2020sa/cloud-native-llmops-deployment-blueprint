import importlib.util
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "generate_supply_chain_evidence.py"
SPEC = importlib.util.spec_from_file_location("generate_supply_chain_evidence", SCRIPT_PATH)
assert SPEC and SPEC.loader
generate_supply_chain_evidence = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generate_supply_chain_evidence)


def test_supply_chain_evidence_generates_sbom_and_claim_boundary(tmp_path):
    result = generate_supply_chain_evidence.build_evidence(tmp_path)
    assert "not a claim" in result["claim_boundary"]
    assert result["sbom"]["components"]
    assert result["sbom"]["artifacts"]
    assert "image_scan" in result
    assert "image_signing" in result
    assert Path(result["reports"]["json"]).exists()
    assert Path(result["reports"]["markdown"]).exists()


def test_compose_images_are_not_latest_tagged(tmp_path):
    result = generate_supply_chain_evidence.build_evidence(tmp_path)
    images = result["sbom"]["compose_images"]
    assert images
    assert all(":latest" not in image["image"] for image in images)
    assert not result["image_scan"]["warnings"]


def test_kubernetes_manifests_do_not_use_latest_images():
    manifest_paths = list(Path("k8s").glob("**/*.yaml")) + list(Path("helm").glob("**/*.yaml"))
    latest_references = []
    for path in manifest_paths:
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if "image:" in line and ":latest" in line:
                latest_references.append(f"{path}:{line_number}:{line.strip()}")
            if "tag:" in line and "latest" in line:
                latest_references.append(f"{path}:{line_number}:{line.strip()}")
    assert latest_references == []
