import importlib.util
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "k8s_runtime_proof.py"
SPEC = importlib.util.spec_from_file_location("k8s_runtime_proof", SCRIPT_PATH)
assert SPEC and SPEC.loader
k8s_runtime_proof = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(k8s_runtime_proof)


def test_k8s_runtime_proof_generates_claim_bounded_report(tmp_path, monkeypatch):
    monkeypatch.setattr(k8s_runtime_proof, "REPORT_DIR", tmp_path)
    monkeypatch.setattr(k8s_runtime_proof, "REPORT_JSON", tmp_path / "k8s_runtime_proof.json")
    monkeypatch.setattr(k8s_runtime_proof, "REPORT_MD", tmp_path / "k8s_runtime_proof.md")

    result = k8s_runtime_proof.generate_runtime_proof()

    assert "Do not claim deployed runtime" in result["claim_boundary"]
    assert result["status"] in {"blocked_missing_tools", "rendered_not_applied", "runtime_queried"}
    assert result["reports"]["json"].endswith("k8s_runtime_proof.json")
    assert Path(result["reports"]["markdown"]).exists()
