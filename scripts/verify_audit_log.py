import json

from llmops_rag.security.audit import verify_audit_log


def main() -> None:
    print(json.dumps(verify_audit_log(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
