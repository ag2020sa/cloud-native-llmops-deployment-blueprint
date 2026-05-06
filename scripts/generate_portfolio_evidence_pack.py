import json
import subprocess  # nosec B404
from datetime import UTC, datetime
from pathlib import Path
from shutil import which
from urllib.error import URLError
from urllib.request import Request, urlopen

EVIDENCE_DIR = Path("portfolio/evidence_pack")
SUMMARY_JSON = EVIDENCE_DIR / "evidence_pack.json"
SUMMARY_MD = EVIDENCE_DIR / "evidence_pack.md"
UI_SCREENSHOT = EVIDENCE_DIR / "admin_ui_k8s.png"
RUNTIME_PROOF = Path("deployment/reports/k8s_runtime_proof.json")
SOURCE_INTAKE_EVIDENCE = Path("data/reports/source_intake_evidence.json")


def _run(command: list[str], timeout: int = 30) -> dict:
    try:
        result = subprocess.run(  # nosec B603
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "command": command,
            "returncode": result.returncode,
            "stdout": result.stdout.strip()[-4000:],
            "stderr": result.stderr.strip()[-4000:],
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "command": command,
            "returncode": 124,
            "stdout": (exc.stdout or "").strip()[-4000:] if isinstance(exc.stdout, str) else "",
            "stderr": "command timed out",
        }


def _http_json(url: str, timeout: int = 5, headers: dict[str, str] | None = None) -> dict:
    try:
        request = Request(url, headers=headers or {})
        with urlopen(request, timeout=timeout) as response:  # nosec B310 - local evidence URL.
            body = response.read().decode("utf-8")
            return {"status": "ok", "url": url, "code": response.status, "body": json.loads(body)}
    except (OSError, URLError, json.JSONDecodeError) as exc:
        return {"status": "unavailable", "url": url, "error": f"{exc.__class__.__name__}: {exc}"}


def _http_text_probe(url: str, timeout: int = 5) -> dict:
    try:
        with urlopen(url, timeout=timeout) as response:  # nosec B310 - local evidence URL.
            body = response.read().decode("utf-8", errors="replace")
            return {
                "status": "ok",
                "url": url,
                "code": response.status,
                "bytes": len(body.encode("utf-8")),
                "contains_console": "LLMOps Console" in body,
            }
    except (OSError, URLError) as exc:
        return {"status": "unavailable", "url": url, "error": f"{exc.__class__.__name__}: {exc}"}


def _rag_probe(base_url: str, timeout: int = 8) -> dict:
    payload = json.dumps(
        {
            "question_ar": "ما الذي تتحقق منه الجاهزية قبل اعتبار الخدمة جاهزة؟",
            "tenant_id": "demo",
            "user_id": "portfolio-evidence",
        }
    ).encode("utf-8")
    request = Request(
        f"{base_url}/v1/rag/query",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:  # nosec B310 - local evidence URL.
            body = json.loads(response.read().decode("utf-8"))
            return {
                "status": "ok",
                "code": response.status,
                "audit_event_id": body.get("audit_event_id"),
                "citation_count": len(body.get("citations", [])),
                "retrieved_count": body.get("retrieval_trace", {}).get("retrieved_count"),
                "source_freshness_status": body.get("retrieval_trace", {}).get("source_freshness_status"),
                "policy_decision": body.get("safety", {}).get("policy_decision"),
                "answer_ar_present": bool(body.get("answer_ar")),
            }
    except (OSError, URLError, json.JSONDecodeError) as exc:
        return {"status": "unavailable", "error": f"{exc.__class__.__name__}: {exc}"}


def _capture_ui_screenshot(base_url: str) -> dict:
    chrome = which("google-chrome") or which("chromium") or which("chromium-browser")
    if not chrome:
        return {"status": "skipped", "reason": "chrome_not_found"}
    result = _run(
        [
            chrome,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--window-size=1440,1100",
            f"--screenshot={UI_SCREENSHOT}",
            f"{base_url}/ui/",
        ],
        timeout=30,
    )
    if result["returncode"] == 0 and UI_SCREENSHOT.exists() and UI_SCREENSHOT.stat().st_size > 0:
        return {"status": "captured", "path": str(UI_SCREENSHOT), "bytes": UI_SCREENSHOT.stat().st_size}
    return {"status": "failed", "result": result}


def _load_runtime_proof() -> dict:
    if not RUNTIME_PROOF.exists():
        return {"status": "missing", "path": str(RUNTIME_PROOF)}
    return json.loads(RUNTIME_PROOF.read_text(encoding="utf-8"))


def _load_source_intake_evidence() -> dict:
    if not SOURCE_INTAKE_EVIDENCE.exists():
        return {"status": "missing", "path": str(SOURCE_INTAKE_EVIDENCE)}
    evidence = json.loads(SOURCE_INTAKE_EVIDENCE.read_text(encoding="utf-8"))
    return {
        "status": "ok",
        "path": str(SOURCE_INTAKE_EVIDENCE),
        "sources_loaded": evidence.get("sources_loaded"),
        "parser_evidence": evidence.get("parser_evidence"),
        "claim_boundary": evidence.get("claim_boundary"),
    }


def generate_evidence_pack(base_url: str = "http://127.0.0.1:18081") -> dict:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    runtime_proof = _load_runtime_proof()
    source_intake_evidence = _load_source_intake_evidence()
    result = {
        "generated_at": datetime.now(UTC).isoformat(),
        "claim_boundary": (
            "Portfolio evidence for local demo and local Kubernetes runtime only. "
            "Do not present this as managed cloud production deployment or compliance certification."
        ),
        "base_url": base_url,
        "runtime_proof_status": runtime_proof.get("status"),
        "source_intake_evidence": source_intake_evidence,
        "cluster_context": runtime_proof.get("cluster", {}).get("context", {}).get("stdout"),
        "k8s_pods": runtime_proof.get("cluster", {}).get("pods", {}).get("stdout"),
        "k8s_services": runtime_proof.get("cluster", {}).get("services", {}).get("stdout"),
        "api_readiness": runtime_proof.get("cluster", {}).get("api_readiness", {}).get("stdout"),
        "http_checks": {
            "health": _http_json(f"{base_url}/health"),
            "ready": _http_json(f"{base_url}/ready"),
            "auth_session": _http_json(f"{base_url}/v1/auth/session"),
            "audit_verify": _http_json(f"{base_url}/v1/audit/events/verify"),
            "human_review": _http_json(
                f"{base_url}/v1/human-review",
                headers={"X-Admin-API-Key": "replace-with-demo-admin-key"},
            ),
            "ui": _http_text_probe(f"{base_url}/ui/"),
            "rag_query": _rag_probe(base_url),
        },
        "ui_screenshot": _capture_ui_screenshot(base_url),
        "evidence_paths": {
            "runtime_proof_json": str(RUNTIME_PROOF),
            "runtime_proof_markdown": "deployment/reports/k8s_runtime_proof.md",
            "summary_json": str(SUMMARY_JSON),
            "summary_markdown": str(SUMMARY_MD),
            "ui_screenshot": str(UI_SCREENSHOT),
        },
        "recommended_portfolio_claim": (
            "Built a secure Arabic RAG/LLMOps blueprint with a FastAPI-served Admin/RAG UI, "
            "role-aware access controls, source-grounded response contract, "
            "baseline guardrails, evaluation gates, "
            "Docker Compose smoke proof, and local kind Kubernetes runtime proof."
        ),
    }
    SUMMARY_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    SUMMARY_MD.write_text(_render_markdown(result), encoding="utf-8")
    return result


def _render_markdown(result: dict) -> str:
    health = result["http_checks"]["health"]
    ready = result["http_checks"]["ready"]
    auth_session = result["http_checks"]["auth_session"]
    audit_verify = result["http_checks"]["audit_verify"]
    human_review = result["http_checks"]["human_review"]
    human_review_body = human_review.get("body")
    human_review_count = len(human_review_body) if isinstance(human_review_body, list) else ""
    ui = result["http_checks"]["ui"]
    rag = result["http_checks"]["rag_query"]
    screenshot = result["ui_screenshot"]
    source_intake = result["source_intake_evidence"]
    return "\n".join(
        [
            "# Portfolio Evidence Pack",
            "",
            result["claim_boundary"],
            "",
            f"- Generated At: `{result['generated_at']}`",
            f"- Base URL: `{result['base_url']}`",
            f"- Runtime Proof Status: `{result['runtime_proof_status']}`",
            (
                f"- Source Intake Evidence: `{source_intake.get('status')}` "
                f"sources `{source_intake.get('sources_loaded', '')}`"
            ),
            f"- Source Parser: `{(source_intake.get('parser_evidence') or {}).get('parser_name', '')}`",
            f"- Cluster Context: `{result['cluster_context']}`",
            "",
            "## HTTP Evidence",
            "",
            f"- `/health`: `{health.get('status')}` code `{health.get('code', '')}`",
            f"- `/ready`: `{ready.get('status')}` code `{ready.get('code', '')}`",
            f"- `/v1/auth/session`: `{auth_session.get('status')}` code `{auth_session.get('code', '')}`",
            (
                f"- `/v1/audit/events/verify`: `{audit_verify.get('status')}` "
                f"code `{audit_verify.get('code', '')}`"
            ),
            (
                f"- `/v1/human-review`: `{human_review.get('status')}` "
                f"pending `{human_review_count}`"
            ),
            f"- `/ui/`: `{ui.get('status')}` code `{ui.get('code', '')}` bytes `{ui.get('bytes', '')}`",
            (
                f"- RAG query: `{rag.get('status')}` citations `{rag.get('citation_count', '')}` "
                f"freshness `{rag.get('source_freshness_status', '')}`"
            ),
            f"- UI screenshot: `{screenshot.get('status')}` path `{screenshot.get('path', '')}`",
            "",
            "## Kubernetes Pods",
            "",
            "```text",
            result.get("k8s_pods") or "not captured",
            "```",
            "",
            "## Kubernetes Services",
            "",
            "```text",
            result.get("k8s_services") or "not captured",
            "```",
            "",
            "## API Readiness",
            "",
            "```json",
            result.get("api_readiness") or "{}",
            "```",
            "",
            "## Safe Portfolio Claim",
            "",
            result["recommended_portfolio_claim"],
            "",
        ]
    )


def main() -> None:
    print(json.dumps(generate_evidence_pack(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
