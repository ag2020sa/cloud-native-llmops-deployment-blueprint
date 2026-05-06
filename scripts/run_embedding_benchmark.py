import argparse
import json
import sys

from llmops_rag.evals.embedding_benchmark import run_embedding_benchmark


def main() -> int:
    parser = argparse.ArgumentParser(description="Run local embedding retrieval benchmark.")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--write-report", action="store_true")
    parser.add_argument(
        "--include-optional-sentence-transformers",
        action="store_true",
        help="Attempt to run the optional sentence-transformers adapter without fallback.",
    )
    parser.add_argument(
        "--fail-on-semantic-hash-regression",
        action="store_true",
        help="Fail if the default semantic-hash provider has recall@k below 1.0 on the demo benchmark.",
    )
    args = parser.parse_args()

    result = run_embedding_benchmark(
        include_optional_sentence_transformers=args.include_optional_sentence_transformers,
        top_k=args.top_k,
        write_report=args.write_report,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.fail_on_semantic_hash_regression:
        for provider in result["providers"]:
            if provider.get("provider_id") != "semantic-hash-embedding":
                continue
            if provider["status"] == "completed" and provider["scores"]["recall_at_k"] < 1.0:
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
