import json
import subprocess  # nosec B404
from datetime import UTC, datetime
from pathlib import Path
from shutil import which

REPORT_DIR = Path("deployment/reports")
REPORT_JSON = REPORT_DIR / "k8s_runtime_proof.json"
REPORT_MD = REPORT_DIR / "k8s_runtime_proof.md"


def _run(command: list[str], timeout: int = 60) -> dict:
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


def _tool_versions() -> dict:
    tools = {}
    for tool in ["docker", "kubectl", "kind", "minikube", "helm"]:
        path = which(tool)
        if not path:
            tools[tool] = {"available": False}
            continue
        version_command = [tool, "version"]
        if tool == "docker":
            version_command = [tool, "version", "--format", "{{.Server.Version}}"]
        elif tool == "kubectl":
            version_command = [tool, "version", "--client=true", "--output=json"]
        elif tool == "helm":
            version_command = [tool, "version", "--short"]
        tools[tool] = {"available": True, "path": path, "version": _run(version_command, timeout=20)}
    return tools


def _render_with_kubectl() -> dict:
    kubectl = which("kubectl")
    if not kubectl:
        return {"status": "skipped", "reason": "kubectl_not_installed"}
    renders = {}
    for overlay in ["dev", "staging", "prod"]:
        output_path = REPORT_DIR / f"kustomize_{overlay}.yaml"
        result = _run([kubectl, "kustomize", f"k8s/overlays/{overlay}"], timeout=60)
        renders[overlay] = result
        if result["returncode"] == 0:
            output_path.write_text(result["stdout"] + "\n", encoding="utf-8")
    status = "passed" if all(item["returncode"] == 0 for item in renders.values()) else "failed"
    return {"status": status, "renders": renders}


def _cluster_status() -> dict:
    kubectl = which("kubectl")
    if not kubectl:
        return {"status": "blocked", "reason": "kubectl_not_installed"}
    context = _run([kubectl, "config", "current-context"], timeout=20)
    if context["returncode"] != 0:
        return {"status": "blocked", "reason": "no_current_context", "context": context}
    nodes = _run([kubectl, "get", "nodes", "-o", "wide"], timeout=30)
    namespaces = _run([kubectl, "get", "namespace", "llmops-rag"], timeout=30)
    pods = _run([kubectl, "get", "pods", "-n", "llmops-rag", "-o", "wide"], timeout=30)
    services = _run([kubectl, "get", "services", "-n", "llmops-rag", "-o", "wide"], timeout=30)
    endpoints = _run([kubectl, "get", "endpoints", "-n", "llmops-rag"], timeout=30)
    api_readiness = _run(
        [
            kubectl,
            "exec",
            "-n",
            "llmops-rag",
            "deployment/llmops-rag-api",
            "--",
            "python",
            "-c",
            (
                "import json, urllib.request; "
                "data=json.loads(urllib.request.urlopen('http://127.0.0.1:8000/ready', timeout=5).read()); "
                "print(json.dumps(data, ensure_ascii=False, sort_keys=True))"
            ),
        ],
        timeout=20,
    )
    return {
        "status": "queried",
        "context": context,
        "nodes": nodes,
        "namespace": namespaces,
        "pods": pods,
        "services": services,
        "endpoints": endpoints,
        "api_readiness": api_readiness,
    }


def generate_runtime_proof() -> dict:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    tools = _tool_versions()
    render = _render_with_kubectl()
    cluster = _cluster_status()
    status = "blocked_missing_tools"
    if render.get("status") == "passed" and cluster.get("status") == "queried":
        status = "runtime_queried"
    elif render.get("status") == "passed":
        status = "rendered_not_applied"
    result = {
        "generated_at": datetime.now(UTC).isoformat(),
        "status": status,
        "claim_boundary": (
            "Kubernetes runtime evidence report. Do not claim deployed runtime unless this report "
            "contains a queried cluster, namespace, pods, and service readiness evidence."
        ),
        "tools": tools,
        "render": render,
        "cluster": cluster,
        "next_action": (
            "Install kubectl and kind/minikube, then apply k8s/overlays/dev "
            "and capture pod/service readiness."
            if status == "blocked_missing_tools"
            else "Capture screenshots and readiness output from the running cluster."
        ),
    }
    REPORT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    REPORT_MD.write_text(_render_markdown(result), encoding="utf-8")
    result["reports"] = {"json": str(REPORT_JSON), "markdown": str(REPORT_MD)}
    return result


def _render_markdown(result: dict) -> str:
    tools = result["tools"]
    lines = [
        "# Kubernetes Runtime Proof",
        "",
        result["claim_boundary"],
        "",
        f"- Generated At: `{result['generated_at']}`",
        f"- Status: `{result['status']}`",
        "",
        "## Tools",
        "",
        "| Tool | Available |",
        "|---|---:|",
    ]
    lines.extend(f"| {tool} | {data.get('available', False)} |" for tool, data in sorted(tools.items()))
    lines.extend(
        [
            "",
            "## Render",
            "",
            f"- Status: `{result['render'].get('status')}`",
            f"- Reason: `{result['render'].get('reason', '')}`",
            "",
            "## Cluster",
            "",
            f"- Status: `{result['cluster'].get('status')}`",
            f"- Reason: `{result['cluster'].get('reason', '')}`",
            (
                "- API Readiness Return Code: "
                f"`{result['cluster'].get('api_readiness', {}).get('returncode', '')}`"
            ),
            "",
            "## Next Action",
            "",
            result["next_action"],
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    print(json.dumps(generate_runtime_proof(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
