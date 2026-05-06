import argparse
import sys

from llmops_rag.evals.golden_runner import run_golden_evaluation

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run baseline LLMOps evaluation gates.")
    parser.add_argument("--fail-on-gate-failure", action="store_true")
    parser.add_argument("--write-report", action="store_true")
    args = parser.parse_args()

    result = run_golden_evaluation(write_report=args.write_report)
    print(result)
    if args.fail_on_gate_failure and result.get("status") != "pass":
        sys.exit(1)
