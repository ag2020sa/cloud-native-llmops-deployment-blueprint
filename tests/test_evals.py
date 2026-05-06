from llmops_rag.evals import golden_runner
from llmops_rag.evals.golden_runner import run_golden_evaluation


def test_golden_evaluation_loads_cases_and_gates():
    result = run_golden_evaluation()
    assert result["status"] in {"pass", "fail"}
    assert result["run_id"].startswith("eval_")
    assert result["metadata"]["dataset_path"]
    assert result["goldens_loaded"] == 6
    assert len(result["cases"]) == 6
    assert "retrieval_precision" in result["gates"]
    assert "citation_accuracy" in result["gates"]
    assert {case["id"] for case in result["cases"]} >= {
        "golden_hr_001",
        "golden_security_001",
        "golden_gateway_001",
        "golden_eval_001",
        "golden_runtime_001",
        "golden_audit_001",
    }


def test_golden_evaluation_passes_expanded_demo_pack():
    result = run_golden_evaluation()
    assert result["status"] == "pass"
    assert all(case["status"] == "pass" for case in result["cases"])


def test_golden_evaluation_writes_reports(tmp_path, monkeypatch):
    settings = golden_runner.get_settings()
    monkeypatch.setattr(settings, "evaluation_report_dir", str(tmp_path))

    result = run_golden_evaluation(write_report=True)

    assert result["reports"]["run_id"] == result["run_id"]
    assert tmp_path.joinpath(f"{result['run_id']}.json").exists()
    assert tmp_path.joinpath(f"{result['run_id']}.md").exists()
