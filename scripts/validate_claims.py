import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_EVIDENCE = {
    "architecture/cloud_native_llmops_deployment_blueprint_v2_4k.png": "canonical architecture visual",
    "README.md": "English GitHub README",
    "README_AR.md": "Arabic README",
    "IMPLEMENTATION_STATUS.md": "status ledger",
    "CLAIMS_LEDGER.md": "claims ledger",
    "LICENSE.md": "license",
    ".env.example": "safe environment example",
    ".github/workflows/ci.yml": "CI workflow",
    "src/llmops_rag/main.py": "FastAPI app",
    "src/llmops_rag/llm_gateway/gateway.py": "model gateway scaffold",
    "src/llmops_rag/rag/parsers.py": "document parser scaffold",
    "src/llmops_rag/rag/indexer.py": "source indexing path",
    "src/llmops_rag/security/audit.py": "audit logging baseline",
    "tests/test_health.py": "API tests",
    "tests/test_document_upload_intake.py": "document upload tests",
    "tests/test_evals.py": "evaluation gate tests",
    "k8s/base/deployment-api.yaml": "Kubernetes deployment",
    "helm/llmops-rag/Chart.yaml": "Helm chart",
    "gitops/argocd/application-dev.yaml": "GitOps example",
    "observability/otel-collector-config.yaml": "OpenTelemetry collector config",
    "security/owasp_llm_top10_test_plan.md": "AI security test plan",
    "security/pdpl_nca_alignment.md": "Saudi compliance alignment",
    "evaluation/rag_eval_plan.md": "RAG evaluation plan",
    "docs/cv_bullets.md": "CV wording guidance",
    "pyproject.toml": "Python package metadata",
}

REQUIRED_CLASSIFICATIONS = {
    "Implemented",
    "Scaffolded",
    "Documented Blueprint",
    "Not Yet Implemented",
}

FORBIDDEN_OVERCLAIMS = [
    "Production-ready reference architecture",
    "is production deployed",
    "is deployed at scale",
    "is certified compliant",
    "NCA certified",
    "PDPL certified",
]

MARKDOWN_FILES = [
    "README.md",
    "README_AR.md",
    "CLAIMS_LEDGER.md",
    "IMPLEMENTATION_STATUS.md",
    "docs/cv_bullets.md",
    "docs/portfolio_project_page.md",
    "docs/case_study.md",
]

LINK_PATTERN = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
IMAGE_PATTERN = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
LOCAL_MNT_DATA_PREFIX = "/" + "mnt" + "/" + "data"
FILE_URI_PREFIX = "file" + "://"


def _exists(path: str) -> bool:
    return (ROOT / path).exists()


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def _is_local_link(target: str) -> bool:
    return not (
        target.startswith("http://")
        or target.startswith("https://")
        or target.startswith("mailto:")
        or target.startswith("#")
    )


def _normalise_target(target: str) -> str:
    target = target.split("#", 1)[0].strip()
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1]
    return target


def check_required_evidence(errors: list[str]) -> None:
    for path, description in REQUIRED_EVIDENCE.items():
        if not _exists(path):
            errors.append(f"Missing {description}: {path}")


def check_claim_classifications(errors: list[str]) -> None:
    ledger = _read("CLAIMS_LEDGER.md")
    missing = [classification for classification in REQUIRED_CLASSIFICATIONS if classification not in ledger]
    if missing:
        errors.append(f"CLAIMS_LEDGER.md missing classifications: {', '.join(sorted(missing))}")


def check_overclaims(errors: list[str]) -> None:
    for path in ["README.md", "README_AR.md", "CLAIMS_LEDGER.md", "IMPLEMENTATION_STATUS.md"]:
        text = _read(path).lower()
        for phrase in FORBIDDEN_OVERCLAIMS:
            if phrase.lower() in text:
                errors.append(f"Potential overclaim in {path}: {phrase}")


def check_local_paths(errors: list[str]) -> None:
    for path in MARKDOWN_FILES:
        text = _read(path)
        if LOCAL_MNT_DATA_PREFIX in text or FILE_URI_PREFIX in text:
            errors.append(f"Local-only path found in {path}")


def check_markdown_links(errors: list[str]) -> None:
    for path in MARKDOWN_FILES:
        base = ROOT / path
        text = base.read_text(encoding="utf-8")
        for pattern in (LINK_PATTERN, IMAGE_PATTERN):
            for match in pattern.finditer(text):
                target = _normalise_target(match.group(1))
                if not target or not _is_local_link(target):
                    continue
                if target.startswith("/"):
                    errors.append(f"Absolute local link in {path}: {target}")
                    continue
                if not (base.parent / target).exists():
                    errors.append(f"Broken local link in {path}: {target}")


def check_license(errors: list[str]) -> None:
    license_text = _read("LICENSE.md")
    if "MIT License" not in license_text or "Permission is hereby granted" not in license_text:
        errors.append("LICENSE.md is not a valid MIT license text")


def check_gitignore(errors: list[str]) -> None:
    gitignore = _read(".gitignore")
    required_patterns = [
        ".env",
        ".env.*",
        "!.env.example",
        ".venv/",
        "__pycache__/",
        ".pytest_cache/",
        ".ruff_cache/",
        "node_modules/",
        "audit_events.jsonl",
        "evaluation/reports/*.json",
        "portfolio/evidence_pack/*.json",
    ]
    missing = [pattern for pattern in required_patterns if pattern not in gitignore]
    if missing:
        errors.append(f".gitignore missing patterns: {', '.join(missing)}")


def check_ci_workflow(errors: list[str]) -> None:
    workflow = _read(".github/workflows/ci.yml")
    required_snippets = [
        'python -m pip install -e ".[dev]"',
        "pytest -q",
        "python scripts/validate_claims.py",
        "scripts/validate_deployment_manifests.py",
        "scripts/run_evals.py --fail-on-gate-failure",
    ]
    missing = [snippet for snippet in required_snippets if snippet not in workflow]
    if missing:
        errors.append(f"CI workflow missing required validation steps: {', '.join(missing)}")


def check_readme_images_are_relative(errors: list[str]) -> None:
    readme = _read("README.md")
    for match in IMAGE_PATTERN.finditer(readme):
        target = _normalise_target(match.group(1))
        if target.startswith(("http://", "https://", "/", FILE_URI_PREFIX)):
            errors.append(f"README.md image must use a relative path: {target}")


def check_pyproject(errors: list[str]) -> None:
    pyproject = _read("pyproject.toml")
    required_snippets = [
        "[project]",
        'requires-python = ">=3.11"',
        "[project.optional-dependencies]",
        "dev = [",
        "[tool.pytest.ini_options]",
    ]
    missing = [snippet for snippet in required_snippets if snippet not in pyproject]
    if missing:
        errors.append(f"pyproject.toml missing packaging/test metadata: {', '.join(missing)}")


def main() -> int:
    errors: list[str] = []
    check_required_evidence(errors)
    check_claim_classifications(errors)
    check_overclaims(errors)
    check_local_paths(errors)
    check_markdown_links(errors)
    check_license(errors)
    check_gitignore(errors)
    check_ci_workflow(errors)
    check_readme_images_are_relative(errors)
    check_pyproject(errors)

    if errors:
        print("CLAIMS_VALIDATION_FAILED")
        for error in errors:
            print(f"- {error}")
        return 1

    print("CLAIMS_VALIDATION_OK")
    print(f"Evidence files checked: {len(REQUIRED_EVIDENCE)}")
    print(f"Markdown files checked: {len(MARKDOWN_FILES)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
