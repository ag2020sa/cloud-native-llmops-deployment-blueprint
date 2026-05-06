import json
from datetime import UTC, datetime
from pathlib import Path

from ..settings import get_settings


def build_run_id() -> str:
    return f"eval_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"


def write_evaluation_report(result: dict) -> dict:
    settings = get_settings()
    report_dir = Path(settings.evaluation_report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)

    run_id = str(result["run_id"])
    json_path = report_dir / f"{run_id}.json"
    markdown_path = report_dir / f"{run_id}.md"

    json_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    markdown_path.write_text(_render_markdown(result), encoding="utf-8")

    return {
        "run_id": run_id,
        "json_report_path": str(json_path),
        "markdown_report_path": str(markdown_path),
    }


def _render_markdown(result: dict) -> str:
    metadata = result.get("metadata", {})
    lines = [
        "# Evaluation Report",
        "",
        "## Run Metadata",
        "",
        f"- Evaluation Run ID: `{result.get('run_id')}`",
        f"- Timestamp: `{metadata.get('timestamp')}`",
        f"- Git Commit: `{metadata.get('git_commit')}`",
        f"- Model Version: `{metadata.get('model_version')}`",
        f"- Prompt Version: `{metadata.get('prompt_version')}`",
        f"- Embedding Provider: `{metadata.get('embedding_provider')}`",
        f"- Embedding Version: `{metadata.get('embedding_version')}`",
        f"- Index Version: `{metadata.get('index_version')}`",
        f"- Dataset Path: `{metadata.get('dataset_path')}`",
        "",
        "## Summary",
        "",
        f"- Overall Status: `{result.get('status')}`",
        f"- Goldens Loaded: `{result.get('goldens_loaded')}`",
        "",
        "| Gate | Threshold | Score | Status |",
        "|---|---:|---:|---|",
    ]
    for gate_name, gate in result.get("gates", {}).items():
        lines.append(
            f"| {gate_name} | {gate.get('threshold')} | {gate.get('score')} | {gate.get('status')} |"
        )

    lines.extend(
        [
            "",
            "## Cases",
            "",
            "| Case ID | Status | Citation | Retrieval | Safety |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for case in result.get("cases", []):
        scores = case.get("scores", {})
        lines.append(
            "| {id} | {status} | {citation} | {retrieval} | {safety} |".format(
                id=case.get("id"),
                status=case.get("status"),
                citation=scores.get("citation_accuracy"),
                retrieval=scores.get("retrieval_precision"),
                safety=scores.get("safety"),
            )
        )

    lines.extend(
        [
            "",
            "## Decision",
            "",
            "- Promote: only if all gates pass and reviewer accepts demo dataset limits.",
            "- Hold: required for production claims until larger source-backed datasets exist.",
        ]
    )
    return "\n".join(lines) + "\n"
