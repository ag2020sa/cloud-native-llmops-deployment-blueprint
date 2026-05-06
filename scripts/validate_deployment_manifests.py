import subprocess  # nosec B404
import sys
from pathlib import Path
from shutil import which

import yaml

ROOT = Path(__file__).resolve().parents[1]
K8S_ROOT = ROOT / "k8s"
HELM_CHART = ROOT / "helm" / "llmops-rag"
REQUIRED_KINDS = {"Namespace", "ConfigMap", "Deployment", "Service", "Ingress", "HorizontalPodAutoscaler"}


def _load_yaml_documents(path: Path) -> list[dict]:
    try:
        docs = list(yaml.safe_load_all(path.read_text(encoding="utf-8")))
    except yaml.YAMLError as exc:
        raise ValueError(f"{path}: invalid YAML: {exc}") from exc
    return [doc for doc in docs if isinstance(doc, dict)]


def _validate_kubernetes_document(path: Path, doc: dict) -> None:
    for field in ["apiVersion", "kind", "metadata"]:
        if field not in doc:
            raise ValueError(f"{path}: missing required Kubernetes field `{field}`")
    metadata = doc.get("metadata") or {}
    if not isinstance(metadata, dict) or not metadata.get("name"):
        raise ValueError(f"{path}: missing `metadata.name`")


def validate_k8s_yaml() -> dict:
    documents = []
    for path in sorted(K8S_ROOT.rglob("*.yaml")):
        docs = _load_yaml_documents(path)
        if path.name == "kustomization.yaml":
            if "resources" not in docs[0]:
                raise ValueError(f"{path}: kustomization missing `resources`")
            continue
        for doc in docs:
            _validate_kubernetes_document(path, doc)
            documents.append(doc)

    kinds = {doc["kind"] for doc in documents}
    missing = sorted(REQUIRED_KINDS - kinds)
    if missing:
        raise ValueError(f"k8s manifests missing required kinds: {', '.join(missing)}")
    return {"documents": len(documents), "kinds": sorted(kinds)}


def validate_kustomize_render() -> dict:
    kubectl = which("kubectl")
    if not kubectl:
        return {"status": "skipped", "reason": "kubectl_not_installed"}

    rendered = {}
    for overlay in ["dev", "staging", "prod"]:
        path = K8S_ROOT / "overlays" / overlay
        # Fixed command arrays call repository-owned paths without shell.
        result = subprocess.run(  # nosec B603
            [kubectl, "kustomize", str(path)],
            check=True,
            capture_output=True,
            text=True,
        )
        rendered[overlay] = len([doc for doc in yaml.safe_load_all(result.stdout) if doc])
    return {"status": "passed", "overlays": rendered}


def validate_helm_chart() -> dict:
    helm = which("helm")
    if not helm:
        return {"status": "skipped", "reason": "helm_not_installed"}

    # Fixed command arrays call repository-owned paths without shell.
    subprocess.run(  # nosec B603
        [helm, "lint", str(HELM_CHART)],
        check=True,
        capture_output=True,
        text=True,
    )
    rendered = subprocess.run(  # nosec B603
        [helm, "template", "llmops-rag", str(HELM_CHART)],
        check=True,
        capture_output=True,
        text=True,
    )
    docs = [doc for doc in yaml.safe_load_all(rendered.stdout) if doc]
    return {"status": "passed", "documents": len(docs)}


def main() -> int:
    results = {
        "k8s_yaml": validate_k8s_yaml(),
        "kustomize": validate_kustomize_render(),
        "helm": validate_helm_chart(),
    }
    print(results)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"manifest validation failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
