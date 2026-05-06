import argparse
import hashlib
import json
import shutil
import subprocess  # nosec B404
from datetime import UTC, datetime
from pathlib import Path

import yaml

DEFAULT_REPORT_DIR = Path("security/reports/supply-chain")
DEFAULT_IMAGE = "ghcr.io/example/llmops-rag-api:0.1.0"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _requirement_components(paths: list[Path]) -> list[dict]:
    components: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for path in paths:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            value = line.strip()
            if not value or value.startswith("#") or value.startswith("-r "):
                continue
            name = value
            version = "unlocked"
            for separator in [">=", "==", "~=", "<=", ">"]:
                if separator in value:
                    name, version = value.split(separator, 1)
                    break
            key = (name.strip(), version.strip())
            if key in seen:
                continue
            seen.add(key)
            components.append(
                {
                    "type": "library",
                    "name": key[0],
                    "version": key[1],
                    "scope": "required" if path.name == "requirements.txt" else "development_or_optional",
                    "evidence": str(path),
                }
            )
    return components


def _compose_images(path: Path) -> list[dict]:
    if not path.exists():
        return []
    loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    services = loaded.get("services", {})
    images: list[dict] = []
    for service_name, service in sorted(services.items()):
        image = service.get("image")
        if image:
            images.append(
                {
                    "service": service_name,
                    "image": image,
                    "pinned": (
                        ":latest" not in image and "@" in image
                        or (":" in image and ":latest" not in image)
                    ),
                }
            )
    return images


def _run_command(command: list[str], timeout: int = 120) -> dict:
    try:
        result = subprocess.run(  # nosec B603 - command list is controlled by this script.
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "command": command,
            "returncode": result.returncode,
            "stdout": result.stdout.strip()[-8000:],
            "stderr": result.stderr.strip()[-8000:],
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "command": command,
            "returncode": 124,
            "stdout": (exc.stdout or "").strip()[-8000:] if isinstance(exc.stdout, str) else "",
            "stderr": "command timed out",
        }


def _tool_report(tool: str, version_args: list[str] | None = None) -> dict:
    path = shutil.which(tool)
    report = {"available": path is not None, "path": path}
    if path and version_args:
        report["version"] = _run_command([path, *version_args], timeout=20)
    return report


def _docker_image_inspect(image: str) -> dict:
    docker = shutil.which("docker")
    if not docker:
        return {"status": "tool_missing", "tool": "docker", "image": image}
    result = _run_command([docker, "image", "inspect", image], timeout=30)
    if result["returncode"] != 0:
        return {"status": "image_unavailable", "tool": "docker", "image": image, "result": result}
    loaded = json.loads(result["stdout"])
    image_data = loaded[0] if loaded else {}
    return {
        "status": "inspected",
        "tool": "docker",
        "image": image,
        "id": image_data.get("Id"),
        "repo_tags": image_data.get("RepoTags", []),
        "repo_digests": image_data.get("RepoDigests", []),
        "created": image_data.get("Created"),
        "architecture": image_data.get("Architecture"),
        "os": image_data.get("Os"),
        "size_bytes": image_data.get("Size"),
        "healthcheck": image_data.get("Config", {}).get("Healthcheck"),
    }


def _syft_sbom(image: str) -> dict:
    syft = shutil.which("syft")
    if not syft:
        return {"status": "tool_missing", "tool": "syft", "image": image}
    result = _run_command([syft, image, "-o", "syft-json"], timeout=180)
    return {
        "status": "completed" if result["returncode"] == 0 else "failed",
        "tool": "syft",
        "image": image,
        "result": result,
    }


def _trivy_scan(image: str) -> dict:
    trivy = shutil.which("trivy")
    if not trivy:
        return {"status": "tool_missing", "tool": "trivy", "image": image}
    result = _run_command(
        [
            trivy,
            "image",
            "--format",
            "json",
            "--severity",
            "HIGH,CRITICAL",
            "--ignore-unfixed",
            image,
        ],
        timeout=240,
    )
    vulnerability_count = None
    if result["returncode"] == 0 and result["stdout"]:
        try:
            loaded = json.loads(result["stdout"])
            vulnerability_count = sum(
                len(item.get("Vulnerabilities") or []) for item in loaded.get("Results", [])
            )
        except json.JSONDecodeError:
            vulnerability_count = None
    return {
        "status": "completed" if result["returncode"] == 0 else "failed",
        "tool": "trivy",
        "image": image,
        "high_or_critical_vulnerabilities": vulnerability_count,
        "result": result,
    }


def _cosign_evidence(image: str) -> dict:
    cosign = shutil.which("cosign")
    if not cosign:
        return {"status": "tool_missing", "tool": "cosign", "image": image}
    result = _run_command([cosign, "triangulate", image], timeout=60)
    return {
        "status": "triangulated" if result["returncode"] == 0 else "not_signed_or_unavailable",
        "tool": "cosign",
        "image": image,
        "result": result,
        "notes": "This does not sign the image; it only checks signature artifact discovery.",
    }


def build_evidence(report_dir: Path = DEFAULT_REPORT_DIR, image: str = DEFAULT_IMAGE) -> dict:
    report_dir.mkdir(parents=True, exist_ok=True)
    requirement_paths = [
        Path("requirements.txt"),
        Path("requirements-dev.txt"),
        Path("requirements-optional.txt"),
    ]
    artifact_paths = [
        Path("Dockerfile"),
        Path("docker-compose.yml"),
        Path(".github/workflows/ci.yml"),
        *requirement_paths,
    ]
    existing_artifacts = [path for path in artifact_paths if path.exists()]
    tools = {
        "syft": _tool_report("syft", ["version"]),
        "trivy": _tool_report("trivy", ["--version"]),
        "cosign": _tool_report("cosign", ["version", "--json"]),
        "docker": _tool_report("docker", ["version", "--format", "{{.Server.Version}}"]),
    }
    compose_images = _compose_images(Path("docker-compose.yml"))
    unpinned_images = [item["image"] for item in compose_images if not item["pinned"]]
    docker_image = _docker_image_inspect(image)
    syft_sbom = _syft_sbom(image)
    trivy_scan = _trivy_scan(image)
    cosign_evidence = _cosign_evidence(image)
    result = {
        "generated_at": datetime.now(UTC).isoformat(),
        "claim_boundary": (
            "Local supply-chain evidence for portfolio/demo use. This is not a claim that images are "
            "published, signed, policy-enforced, or production scanned unless the corresponding tool "
            "evidence has status=completed."
        ),
        "target_image": image,
        "sbom": {
            "format": "cyclonedx-like-json",
            "components": _requirement_components(requirement_paths),
            "artifacts": [{"path": str(path), "sha256": _sha256(path)} for path in existing_artifacts],
            "compose_images": compose_images,
        },
        "tool_availability": tools,
        "docker_image": docker_image,
        "syft_sbom": syft_sbom,
        "image_scan": {
            "status": trivy_scan["status"],
            "tool": "trivy",
            "target_image": image,
            "execution": trivy_scan,
            "notes": "Install Trivy in CI or locally for real container vulnerability scanning."
            if trivy_scan["status"] == "tool_missing"
            else "Trivy execution evidence captured locally.",
            "warnings": [f"image_not_digest_pinned:{image}" for image in unpinned_images],
        },
        "image_signing": {
            "status": cosign_evidence["status"],
            "tool": "cosign",
            "target_image": image,
            "execution": cosign_evidence,
            "notes": "Use keyless or KMS-backed cosign signing after image build and registry push."
            if cosign_evidence["status"] == "tool_missing"
            else "Cosign signature discovery evidence captured locally.",
        },
    }
    json_path = report_dir / "supply_chain_evidence.json"
    markdown_path = report_dir / "supply_chain_evidence.md"
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown_path.write_text(_render_markdown(result), encoding="utf-8")
    result["reports"] = {"json": str(json_path), "markdown": str(markdown_path)}
    return result


def _render_markdown(result: dict) -> str:
    tools = result["tool_availability"]
    image = result["docker_image"]
    lines = [
        "# Supply Chain Evidence",
        "",
        result["claim_boundary"],
        "",
        f"- Generated At: `{result['generated_at']}`",
        f"- Target Image: `{result['target_image']}`",
        f"- Components: `{len(result['sbom']['components'])}`",
        f"- Artifacts Hashed: `{len(result['sbom']['artifacts'])}`",
        f"- Docker Image Status: `{image['status']}`",
        f"- Docker Image ID: `{image.get('id', '')}`",
        "",
        "## Tool Availability",
        "",
        "| Tool | Available |",
        "|---|---:|",
    ]
    lines.extend(f"| {tool} | {report['available']} |" for tool, report in sorted(tools.items()))
    lines.extend(
        [
            "",
            "## Syft SBOM",
            "",
            f"- Status: `{result['syft_sbom']['status']}`",
            f"- Tool: `{result['syft_sbom']['tool']}`",
            "",
            "## Image Scan",
            "",
            f"- Status: `{result['image_scan']['status']}`",
            f"- Tool: `{result['image_scan']['tool']}`",
            f"- Notes: {result['image_scan']['notes']}",
            "",
            "## Image Signing",
            "",
            f"- Status: `{result['image_signing']['status']}`",
            f"- Tool: `{result['image_signing']['tool']}`",
            f"- Notes: {result['image_signing']['notes']}",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate baseline supply-chain evidence.")
    parser.add_argument("--report-dir", default=str(DEFAULT_REPORT_DIR))
    parser.add_argument("--image", default=DEFAULT_IMAGE)
    args = parser.parse_args()
    print(json.dumps(build_evidence(Path(args.report_dir), image=args.image), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
